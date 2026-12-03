# kai-jobs-manual.ps1 —— kai-mode 后台 job 的手动激活入口（默认无计划任务）
#
# 语义：不再由 Windows 计划任务定点唤醒；由人或 OpenBot routine 手动触发。
#   纯脚本执行，不启动 agent 会话；跑完渲染一张自包含状态页。
#
# 用法：
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\kai-jobs-manual.ps1
#       # 全部 job 强制跑一遍（catch-up --force），再出状态页
#   powershell ... -File scripts\kai-jobs-manual.ps1 -Job dream-nightly
#       # 只跑一个 job
#   powershell ... -File scripts\kai-jobs-manual.ps1 -NoRun -Open
#       # 不跑，只按现有状态出页并打开（纯读：绝不触发执行与投影同步）
#
# 投影同步说明（R8）：OpenBot AGENTS 投影有自己的显式入口
#   scripts\render-openbot.py --apply，本脚本默认不再顺手同步；
#   确需连带同步时显式加 -SyncProjection。-NoRun 路径永远不同步。
#
# 计划任务已注销；如要恢复定时，仍走 scripts\kai-jobs-schedule.ps1 -Install（唯一入口）。

param(
    [string[]]$Job = @(),
    [switch]$NoRun,
    [switch]$Open,
    [switch]$SyncProjection
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$runner = Join-Path $repo "scripts\job_runner.py"
$dash = Join-Path $repo "scripts\jobs-dashboard.py"

function Resolve-Python {
    $venv = @(
        (Join-Path $repo ".venv\Scripts\python.exe"),
        (Join-Path $repo "venv\Scripts\python.exe")
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($venv) { return $venv }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    throw "未找到 python，无法运行 job_runner.py"
}

$python = Resolve-Python
$failed = 0
$skipped = 0
$succeeded = 0

if (-not $NoRun) {
    Push-Location $repo
    try {
        if ($Job.Count -gt 0) {
            foreach ($name in $Job) {
                Write-Host "[manual] 运行 job：$name"
                & $python $runner run --job $name --force
                $runCode = $LASTEXITCODE
                if ($runCode -eq 0) { $succeeded++ }
                elseif ($runCode -eq 2) { $skipped++ }
                else { $failed++ }
            }
        } else {
            Write-Host "[manual] 运行全部 job（catch-up --force）"
            & $python $runner catch-up --force
            $runCode = $LASTEXITCODE
            if ($runCode -eq 0) { $succeeded++ }
            elseif ($runCode -eq 2) { $skipped++ }
            else { $failed++ }
        }
    } finally {
        Pop-Location
    }
}

Write-Host "[manual] 渲染状态页"
$dashArgs = @($dash)
if ($Open) { $dashArgs += "--open" }
& $python @dashArgs
$dashCode = $LASTEXITCODE

# OpenBot AGENTS 投影（正本 → 落点）是显式动作，不再是 manual 激活的顺手兜底：
# -NoRun 路径（纯读）永远不同步；其余路径也只在显式要求时同步。
if ($SyncProjection -and (-not $NoRun)) {
    Write-Host "[manual] 同步 OpenBot AGENTS 投影（正本 → 落点，显式要求）"
    & $python (Join-Path $repo "scripts\render-openbot.py") --apply
    if ($LASTEXITCODE -ne 0) { $failed++ }
}

if ($failed -gt 0) {
    Write-Host "[manual] 有 $failed 个 job 失败，见状态页红卡。" -ForegroundColor Red
    exit 1
}
if ($dashCode -ne 0) { exit $dashCode }
if ($skipped -gt 0 -and $succeeded -eq 0) {
    Write-Host "[manual] 全部 job 均跳过。"
    exit 2
}
Write-Host "[manual] 完成。"
exit 0
