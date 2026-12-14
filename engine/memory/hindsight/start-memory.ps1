<#
.SYNOPSIS
    Hindsight memory service launcher (repo edition).

.DESCRIPTION
    Replaces D:\kaikaikid\tools\hindsight\start-hindsight.bat after the 2026-12-01 migration
    (handoff/2026-12/plan-hindsight-into-kaimode.md §3.4-2 / §3.5-1).

    Starts, in order, with reuse-if-already-listening:
      1) EG2 512-dim embedding stack (llama.cpp backend + proxy)
           llama-server.exe (GGUF Q8_0, CUDA)  127.0.0.1:8899   <- inference
           llama_embed_proxy.py (prefix+512 MRL) 127.0.0.1:8890 <- OpenAI face
           (torch server eg2_embedding_server.py retired 2026-12-07; drop-in,
            cosine 0.999868 against the existing 512-dim vector space)
      2) Hindsight API                  127.0.0.1:8888  -> pg0://<instance>
      3) Review UI                      127.0.0.1:8889

    All runtime data lives outside the repo; paths come from engine/memory/memory.paths:
      pg0_instance / pg0_instances_root / pg0_data_dir / fts_index / backup_root / venv
    Logs go to <data root>\logs (next to the pg0 instance), never inside the repo.

    venv resolution order: -Venv parameter > $env:KAI_HINDSIGHT_VENV > memory.paths venv > built-in default.
    The venv is NOT moved by this migration; only referenced.

.PARAMETER Stop
    Stop embedding (8899 / 8890) / API / UI processes listening on 8899 / 8890 / 8888 / 8889.

.PARAMETER Status
    Print port, health and pg0 data_dir, then exit. Starts nothing.

.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File start-memory.ps1
.EXAMPLE
    powershell -NoProfile -ExecutionPolicy Bypass -File start-memory.ps1 -Status
#>
[CmdletBinding()]
param(
    [switch]$Stop,
    [switch]$Status,
    [switch]$KeepConsole,
    [string]$Venv = "",
    # 'all' is the historical behaviour. The control console calls -Only api / -Only ui so one
    # switch in the web panel starts exactly one service with the same env block as this script.
    [ValidateSet('all','embed','api','ui','console','agg')][string]$Only = 'all'
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Root = $PSScriptRoot                                  # engine/memory/hindsight
$MemoryRoot = Split-Path -Parent $Root                  # engine/memory
$PathsFile = Join-Path $MemoryRoot 'memory.paths'
$DefaultVenv = 'D:\kaikaikid\tools\hindsight-venv'

# Embedding backend (since 2026-12-07): llama.cpp GGUF replaces the torch EG2 server.
# Override the install dir with KAI_LLAMA_DIR if llama.cpp moves.
$LlamaDir = $env:KAI_LLAMA_DIR
if (-not $LlamaDir) { $LlamaDir = 'D:\kaikaikid\tools\llama.cpp' }
$LlamaExe = Join-Path $LlamaDir 'llama-server.exe'
$LlamaPort = 8899
$LlamaArgs = @(
    '-m', 'models\embeddinggemma-2-Q8_0.gguf',
    '--mmproj', 'models\mmproj-embeddinggemma-2-Q8_0.gguf',
    '--embeddings', '--pooling', 'mean', '--embd-normalize', '2',
    # -b/-ub 8192 + -c 8192: fills the official shared 8192-token context window
    # (2026-12-10 decision, +877MB VRAM accepted). Pooling never spans ubatches, so -ub is
    # the hard per-document ceiling: measured ~2048 tokens at -ub 2048, ~4096 at -ub 4096,
    # ~8192 at -ub 8192. Only the 8192 pair reaches the official window.
    '-b', '8192', '-ub', '8192',
    '-c', '8192', '-ngl', '99',
    '--host', '127.0.0.1', '--port', '8899'
)

function Read-MemoryPaths {
    param([string]$File)
    $map = @{}
    if (Test-Path $File) {
        foreach ($line in Get-Content -LiteralPath $File -Encoding UTF8) {
            $t = $line.Trim()
            if ($t -eq '' -or $t.StartsWith('#')) { continue }
            $i = $t.IndexOf('=')
            if ($i -lt 1) { continue }
            $map[$t.Substring(0, $i).Trim()] = $t.Substring($i + 1).Trim()
        }
    }
    return $map
}

function Get-MapValue {
    param($Map, [string]$Key, [string]$Fallback)
    if ($Map.ContainsKey($Key) -and $Map[$Key]) { return $Map[$Key] }
    return $Fallback
}

function Test-Port {
    param([int]$Port)
    $null -ne (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue)
}

function Stop-Port {
    param([int]$Port)
    $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    foreach ($c in $conns) {
        try {
            Stop-Process -Id $c.OwningProcess -Force -ErrorAction Stop
            Write-Output ("stopped port {0} pid {1}" -f $Port, $c.OwningProcess)
        } catch {
            Write-Output ("could not stop pid {0} on port {1}: {2}" -f $c.OwningProcess, $Port, $_.Exception.Message)
        }
    }
}

function Wait-Http {
    param([string]$Url, [int]$Seconds = 60)
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $r = Invoke-WebRequest -Uri $Url -TimeoutSec 5 -UseBasicParsing
            if ($r.StatusCode -ge 200 -and $r.StatusCode -lt 300) { return $true }
        } catch {
            Start-Sleep -Milliseconds 700
        }
    }
    return $false
}

# ---------------------------------------------------------------- paths
$paths = Read-MemoryPaths -File $PathsFile
$dataDir = Get-MapValue $paths 'pg0_data_dir' 'D:\kaikaikid\data\kai-mode\memory\pg0\instances\hindsight-512\data'
$instance = Get-MapValue $paths 'pg0_instance' 'hindsight-512'
$instancesRoot = Get-MapValue $paths 'pg0_instances_root' 'D:\kaikaikid\data\kai-mode\memory\pg0\instances'
# <data root>\pg0\instances -> <data root>  (logs live beside pg0/, outside the repo)
$dataRoot = Split-Path -Parent (Split-Path -Parent $instancesRoot)
if (-not $dataRoot) { $dataRoot = Split-Path -Parent $dataDir }
$LogDir = Join-Path $dataRoot 'logs'

if (-not $Venv) {
    if ($env:KAI_HINDSIGHT_VENV) { $Venv = $env:KAI_HINDSIGHT_VENV }
    else { $Venv = Get-MapValue $paths 'venv' $DefaultVenv }
}

$Py = Join-Path $Venv 'Scripts\python.exe'
$Api = Join-Path $Venv 'Scripts\hindsight-api.exe'

# The embedding proxy runs on the SYSTEM python (pythonw.exe = no console window), NOT on the
# hindsight venv. Never resolve this through PATH: `python` here points at the Marvis runtime.
function Resolve-EmbedPy {
    if ($env:KAI_EMBED_PYTHON -and (Test-Path $env:KAI_EMBED_PYTHON)) { return $env:KAI_EMBED_PYTHON }
    $cands = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\pythonw.exe'),
        'C:\Python312\pythonw.exe',
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'),
        'C:\Python312\python.exe'
    )
    foreach ($c in $cands) { if (Test-Path $c) { return $c } }
    throw 'system python not found - set KAI_EMBED_PYTHON to pythonw.exe'
}
$EmbedPy = Resolve-EmbedPy

if ($Status) {
    Write-Output ("repo        : {0}" -f (Split-Path -Parent (Split-Path -Parent $MemoryRoot)))
    Write-Output ("paths file  : {0} (exists={1})" -f $PathsFile, (Test-Path $PathsFile))
    Write-Output ("venv        : {0} (exists={1})" -f $Venv, (Test-Path $Py))
    Write-Output ("embed python: {0} (exists={1})" -f $EmbedPy, (Test-Path $EmbedPy))
    Write-Output ("pg0 instance: {0}" -f $instance)
    Write-Output ("pg0 datadir : {0} (exists={1})" -f $dataDir, (Test-Path $dataDir))
    Write-Output ("log dir     : {0}" -f $LogDir)
    foreach ($p in 8891, 8890, 8899, 8888, 8889, 8788) {
        $c = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
        if ($c) { Write-Output ("port {0,-5}: LISTEN pid={1}" -f $p, $c.OwningProcess) }
        else { Write-Output ("port {0,-5}: -" -f $p) }
    }
    foreach ($pair in @(@(8888, '/health'), @(8890, '/v1/models'), @(8891, '/api/status'))) {
        try {
            $r = Invoke-WebRequest -Uri ("http://127.0.0.1:{0}{1}" -f $pair[0], $pair[1]) -TimeoutSec 5 -UseBasicParsing
            Write-Output ("http {0}{1,-10}: {2}" -f $pair[0], $pair[1], $r.Content.Substring(0, [Math]::Min(160, $r.Content.Length)))
        } catch {
            Write-Output ("http {0}{1,-10}: NOT READY" -f $pair[0], $pair[1])
        }
    }
    exit 0
}

if ($Stop) {
    # -KeepConsole keeps the console alive so the page can report the result of its own click.
    if (-not $KeepConsole) { Stop-Port 8891 }
    Stop-Port 8889
    Stop-Port 8888
    Stop-Port 8890
    Stop-Port $LlamaPort
    Write-Output 'memory service stopped (embedding backend + API + UI + console; pg0 instance left running; use pg0.exe stop if needed)'
    exit 0
}

# ---------------------------------------------------------------- preflight
if (-not (Test-Path $Py)) {
    Write-Output ("FATAL: venv python not found: {0}" -f $Py)
    Write-Output ("Set KAI_HINDSIGHT_VENV or fix the 'venv' line in {0}" -f $PathsFile)
    exit 1
}
if (-not (Test-Path $dataDir)) {
    Write-Output ("FATAL: pg0 data dir not found: {0}" -f $dataDir)
    Write-Output ("Fix the 'pg0_data_dir' line in {0}" -f $PathsFile)
    exit 1
}
if (-not (Test-Path $LogDir)) { New-Item -ItemType Directory -Force -Path $LogDir | Out-Null }

Write-Output '============================================'
Write-Output '  Hindsight memory service - repo edition'
Write-Output '============================================'
Write-Output ("repo : {0}" -f (Split-Path -Parent (Split-Path -Parent $MemoryRoot)))
Write-Output ("venv : {0}" -f $Venv)
Write-Output ("data : {0}" -f $dataDir)
Write-Output ''

# ---------------------------------------------------------------- 1) Embedding
if ($Only -in @('all','embed')) {
Write-Output '[1/4] EG2 512-dim embedding (llama.cpp :8899 -> proxy :8890)...'
# Backend first: llama.cpp does the inference. Only started here when 8899 is idle, so a
# manually launched start-embed.bat keeps owning the process.
if (Test-Port $LlamaPort) {
    Write-Output ('  llama.cpp backend already running on {0}' -f $LlamaPort)
} elseif (Test-Path $LlamaExe) {
    Start-Process -FilePath $LlamaExe -ArgumentList $LlamaArgs `
        -WorkingDirectory $LlamaDir -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir 'llama-embed.log') `
        -RedirectStandardError (Join-Path $LogDir 'llama-embed.err.log') | Out-Null
    if (Wait-Http -Url ('http://127.0.0.1:{0}/health' -f $LlamaPort) -Seconds 180) {
        Write-Output ('  llama.cpp backend ready on {0}' -f $LlamaPort)
    } else {
        Write-Output '  llama.cpp backend NOT READY - see logs\llama-embed.err.log'
    }
} else {
    Write-Output ('  FATAL: llama-server.exe not found: {0} (set KAI_LLAMA_DIR)' -f $LlamaExe)
    exit 1
}
# Then the OpenAI-compatible face upstream already points at (8890).
if (Test-Port 8890) {
    Write-Output '  embedding proxy already running on 8890'
} else {
    Start-Process -FilePath $EmbedPy `
        -ArgumentList (Join-Path $Root 'llama_embed_proxy.py') `
        -WorkingDirectory $Root -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir 'embed-proxy.log') `
        -RedirectStandardError (Join-Path $LogDir 'embed-proxy.err.log') | Out-Null
    if (Wait-Http -Url 'http://127.0.0.1:8890/v1/models' -Seconds 120) { Write-Output '  proxy ready on 8890 (512-dim)' }
    else { Write-Output '  proxy NOT READY - see logs\embed-proxy.err.log' }
}

}
# ---------------------------------------------------------------- 2) API
if ($Only -in @('all','api')) {
Write-Output ("[2/4] Hindsight API (127.0.0.1:8888 -> pg0://{0})..." -f $instance)
# Inherited verbatim from tools\hindsight\start-hindsight.bat (10 vars). Changing any of
# these changes recall quality or the memory gate — do not edit without a migration note.
$env:HINDSIGHT_API_DATABASE_URL              = "pg0://$instance"
$env:HINDSIGHT_MCP_BANK_ID                   = 'agent-30bc9422'
$env:HINDSIGHT_API_LLM_PROVIDER              = 'openai'
$env:HINDSIGHT_API_LLM_API_KEY               = 'magpie'
$env:HINDSIGHT_API_LLM_BASE_URL              = 'http://127.0.0.1:3425/v1'
$env:HINDSIGHT_API_LLM_MODEL                 = 'group/kai-memory'
# 2026-12-03：knowledge page 刷新默认走 reflect 的 30s deadline，大库必然超时
# （Reflect operation timed out after 300 seconds）。后台刷新改用快模型＋不思考，
# 并把 deadline 放宽；不改这些，记忆地图页会一直停在 Generating content。
$env:HINDSIGHT_API_REFLECT_LLM_TIMEOUT                    = '120'
$env:HINDSIGHT_API_MENTAL_MODEL_REFRESH_LLM_TIMEOUT        = '600'
$env:HINDSIGHT_API_MENTAL_MODEL_REFRESH_LLM_MODEL          = 'group/kai-fast'
$env:HINDSIGHT_API_MENTAL_MODEL_REFRESH_LLM_REASONING_EFFORT = 'none'
$env:HINDSIGHT_API_EMBEDDINGS_PROVIDER       = 'openai'
$env:HINDSIGHT_API_EMBEDDINGS_OPENAI_BASE_URL = 'http://127.0.0.1:8890/v1'
$env:HINDSIGHT_API_EMBEDDINGS_OPENAI_MODEL   = 'eg2-512'
$env:HINDSIGHT_API_EMBEDDINGS_OPENAI_DIMENSIONS = '512'
$env:HINDSIGHT_API_RERANKER_PROVIDER         = 'rrf'

if (Test-Port 8888) {
    Write-Output '  API already running'
} else {
    if (-not (Test-Path $Api)) {
        Write-Output ("  FATAL: hindsight-api.exe not found: {0}" -f $Api)
        exit 1
    }
    Start-Process -FilePath $Api `
        -ArgumentList '--host', '127.0.0.1', '--port', '8888' `
        -WorkingDirectory $Root -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir 'server.log') `
        -RedirectStandardError (Join-Path $LogDir 'server.err.log') | Out-Null
    if (Wait-Http -Url 'http://127.0.0.1:8888/health' -Seconds 120) { Write-Output '  API ready' }
    else { Write-Output '  API NOT READY - see logs\server.err.log' }
}

Write-Output 'Final status:'
try {
    $h = (Invoke-WebRequest -Uri 'http://127.0.0.1:8888/health' -TimeoutSec 5 -UseBasicParsing).Content
    Write-Output ("  {0}" -f $h)
} catch {
    Write-Output '  Hindsight: NOT READY - see logs\server.err.log'
}

}
# ---------------------------------------------------------------- 3) UI
if ($Only -in @('all','ui')) {
Write-Output '[3/4] Review UI (127.0.0.1:8889)...'
if (Test-Port 8889) {
    Write-Output '  UI already running'
} else {
    Start-Process -FilePath $Py `
        -ArgumentList (Join-Path $Root 'ui-server.py') `
        -WorkingDirectory $Root -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir 'ui-server.log') `
        -RedirectStandardError (Join-Path $LogDir 'ui-server.err.log') | Out-Null
    if (Wait-Http -Url 'http://127.0.0.1:8889/' -Seconds 60) { Write-Output '  UI ready' }
    else { Write-Output '  UI NOT READY - see logs\ui-server.err.log' }
}

}
# ---------------------------------------------------------------- 4) Console
if ($Only -in @('all','console')) {
Write-Output '[4/4] Control console (127.0.0.1:8891)...'
# Runs on pythonw.exe so it never opens a console window; the page is the only UI.
if (Test-Port 8891) {
    Write-Output '  console already running'
} else {
    Start-Process -FilePath $EmbedPy `
        -ArgumentList (Join-Path $Root 'memory_console.py') `
        -WorkingDirectory $Root -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir 'console.log') `
        -RedirectStandardError (Join-Path $LogDir 'console.err.log') | Out-Null
    if (Wait-Http -Url 'http://127.0.0.1:8891/api/status' -Seconds 60) {
        Write-Output '  console ready - http://127.0.0.1:8891'
    } else { Write-Output '  console NOT READY - see logs\console.err.log' }
}

}
# ---------------------------------------------------------------- 5) Aggregator
# 8892 is the read-only aggregator (engine/console/server.py). It is a separate process from
# the 8891 console on purpose: 8891 owns write actions, 8892 serves nothing but GET.
# -Only agg starts just this one; 'all' starts it last so the other four are already listening.
if ($Only -in @('all','agg')) {
Write-Output '[5/5] Read-only aggregator (127.0.0.1:8892)...'
if (Test-Port 8892) {
    Write-Output '  aggregator already running'
} else {
    $RepoRoot = Split-Path -Parent (Split-Path -Parent $MemoryRoot)
    Start-Process -FilePath $Py `
        -ArgumentList (Join-Path $RepoRoot 'engine\console\server.py'), '--quiet' `
        -WorkingDirectory $RepoRoot -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir 'console-8892.log') `
        -RedirectStandardError (Join-Path $LogDir 'console-8892.err.log') | Out-Null
    if (Wait-Http -Url 'http://127.0.0.1:8892/health' -Seconds 60) {
        Write-Output '  aggregator ready - http://127.0.0.1:8892'
    } else { Write-Output '  aggregator NOT READY - see logs\console-8892.err.log' }
}

}

exit 0
