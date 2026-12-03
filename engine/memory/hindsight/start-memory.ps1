<#
.SYNOPSIS
    Hindsight memory service launcher (repo edition).

.DESCRIPTION
    Replaces D:\kaikaikid\tools\hindsight\start-hindsight.bat after the 2026-12-01 migration
    (handoff/2026-12/plan-hindsight-into-kaimode.md §3.4-2 / §3.5-1).

    Starts, in order, with reuse-if-already-listening:
      1) EG2 512-dim embedding server   127.0.0.1:8890
      2) Hindsight API                  127.0.0.1:8888  -> pg0://<instance>
      3) Review UI                      127.0.0.1:8889

    All runtime data lives outside the repo; paths come from engine/memory/memory.paths:
      pg0_instance / pg0_instances_root / pg0_data_dir / fts_index / backup_root / venv
    Logs go to <data root>\logs (next to the pg0 instance), never inside the repo.

    venv resolution order: -Venv parameter > $env:KAI_HINDSIGHT_VENV > memory.paths venv > built-in default.
    The venv is NOT moved by this migration; only referenced.

.PARAMETER Stop
    Stop EG2 / API / UI processes listening on 8890 / 8888 / 8889.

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
    [string]$Venv = ""
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

$Root = $PSScriptRoot                                  # engine/memory/hindsight
$MemoryRoot = Split-Path -Parent $Root                  # engine/memory
$PathsFile = Join-Path $MemoryRoot 'memory.paths'
$DefaultVenv = 'D:\kaikaikid\tools\hindsight-venv'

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

if ($Status) {
    Write-Output ("repo        : {0}" -f (Split-Path -Parent (Split-Path -Parent $MemoryRoot)))
    Write-Output ("paths file  : {0} (exists={1})" -f $PathsFile, (Test-Path $PathsFile))
    Write-Output ("venv        : {0} (exists={1})" -f $Venv, (Test-Path $Py))
    Write-Output ("pg0 instance: {0}" -f $instance)
    Write-Output ("pg0 datadir : {0} (exists={1})" -f $dataDir, (Test-Path $dataDir))
    Write-Output ("log dir     : {0}" -f $LogDir)
    foreach ($p in 8890, 8888, 8889, 8788) {
        $c = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
        if ($c) { Write-Output ("port {0,-5}: LISTEN pid={1}" -f $p, $c.OwningProcess) }
        else { Write-Output ("port {0,-5}: -" -f $p) }
    }
    foreach ($pair in @(@(8888, '/health'), @(8890, '/v1/models'))) {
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
    Stop-Port 8889
    Stop-Port 8888
    Stop-Port 8890
    Write-Output 'memory service stopped (pg0 instance left running; use pg0.exe stop if needed)'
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

# ---------------------------------------------------------------- 1) EG2
Write-Output '[1/3] EG2 512-dim embedding server (127.0.0.1:8890)...'
if (Test-Port 8890) {
    Write-Output '  EG2 already running'
} else {
    Start-Process -FilePath $Py `
        -ArgumentList (Join-Path $Root 'eg2_embedding_server.py') `
        -WorkingDirectory $Root -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $LogDir 'eg2-server.log') `
        -RedirectStandardError (Join-Path $LogDir 'eg2-server.err.log') | Out-Null
    if (Wait-Http -Url 'http://127.0.0.1:8890/v1/models' -Seconds 120) { Write-Output '  EG2 ready' }
    else { Write-Output '  EG2 NOT READY - see logs\eg2-server.err.log' }
}

# ---------------------------------------------------------------- 2) API
Write-Output ("[2/3] Hindsight API (127.0.0.1:8888 -> pg0://{0})..." -f $instance)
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

# ---------------------------------------------------------------- 3) UI
Write-Output '[3/3] Review UI (127.0.0.1:8889)...'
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

exit 0
