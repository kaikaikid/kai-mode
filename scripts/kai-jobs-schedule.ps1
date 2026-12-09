# kai-jobs-schedule.ps1 —— kai-mode 后台 job 的调度壳（Windows 计划任务入口）
#
# 语义：每日 09:00 或「09:00 之后首次打开应用」补跑，等价 missed_policy=run-once。
#   三个触发器都调本脚本，由 job_runner.py 的 catch_up 判定「本周期是否已成功」：
#     - 09:00 准点触发
#     - 开机登录后触发（关机错过 09:00 的场合，登录后补）
#     - 每 3 小时兜底（长时间挂机休眠/错乱时的第二道保险）
#   已成功的 job 会记一行「本周期已成功，跳过」，不会重复跑。
#
# 用法：
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\kai-jobs-schedule.ps1
#   powershell ... -File scripts\kai-jobs-schedule.ps1 -Force        # 无视去重，全部跑一遍
#   powershell ... -File scripts\kai-jobs-schedule.ps1 -Install      # 注册计划任务
#   powershell ... -File scripts\kai-jobs-schedule.ps1 -Uninstall    # 注销计划任务
#
# 注册情况用 schtasks /Query /TN "kai-mode\" /FO LIST /V 查看。

param(
    [switch]$Force,
    [switch]$Install,
    [switch]$Uninstall
)

$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$runner = Join-Path $repo "scripts\job_runner.py"
$logDir = Join-Path $repo "logs\jobs"
$stateDir = Join-Path $repo "state\jobs"
$schedLog = Join-Path $logDir "scheduler.log"
$modeFile = Join-Path $stateDir "scheduler-mode.json"
$taskRoot = "kai-mode"
$taskPrefix = "$taskRoot\"

New-Item -ItemType Directory -Force -Path $logDir, $stateDir | Out-Null

function Get-SchedulerMode {
    if (-not (Test-Path $modeFile)) { return "manual" }  # 2026-12-03 起默认手动激活
    try {
        $m = (Get-Content -Raw -Path $modeFile | ConvertFrom-Json).mode
        if ($m -eq "scheduled") { return "scheduled" }
        return "manual"
    } catch {
        return "manual"
    }
}

function Set-SchedulerMode([string]$mode) {
    $payload = @{
        mode = $mode
        updated = (Get-Date -Format "yyyy-MM-ddTHH:mm:sszzz")
        note = "manual=手动激活（kai-jobs-manual.ps1）；scheduled=计划任务（-Install 注册）"
    } | ConvertTo-Json -Compress
    Set-Content -Path $modeFile -Value $payload -Encoding UTF8
}

function Resolve-Python {
    $venv = @(
        (Join-Path $repo ".venv\Scripts\python.exe"),
        (Join-Path $repo "venv\Scripts\python.exe")
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($venv) { return $venv }
    # 红线：必须跑在系统默认环境，不能跑在 agent 自己的环境。
    # agent 私有 runtime（...\runtime\python311\python.exe）带版本号，宿主一升级就失效，
    # 因此在 Marvis 会话里直接 Get-Command python 会拿到它。解析顺序：KAI_PYTHON →
    # 系统安装位 → PATH 中非私有的候选。
    if ($env:KAI_PYTHON -and (Test-Path $env:KAI_PYTHON)) { return $env:KAI_PYTHON }
    $system = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'),
        'C:\Python312\python.exe'
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($system) { return $system }
    foreach ($name in @('python3', 'python')) {
        foreach ($cmd in @(Get-Command $name -All -ErrorAction SilentlyContinue)) {
            if ($cmd.Source -match 'Marvis|marvis|[\\/]runtime[\\/]python') { continue }
            return $cmd.Source
        }
    }
    throw "未找到系统 python，无法运行 job_runner.py（可用 KAI_PYTHON 指定解释器）"
}

function Write-SchedLog([string]$msg) {
    $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-ddTHH:mm:sszzz"), $msg
    Add-Content -Path $schedLog -Value $line -Encoding UTF8
}

if ($Uninstall) {
    foreach ($name in @("jobs-daily-0900", "jobs-catchup-logon", "jobs-catchup-3h")) {
        Unregister-ScheduledTask -TaskName "$taskRoot\$name" -Confirm:$false -ErrorAction SilentlyContinue
        Write-Host "已注销 $taskRoot\$name"
    }
    Set-SchedulerMode "manual"
    Write-SchedLog "计划任务已注销；调度模式=manual"
    return
}

if ($Install) {
    # 用 ScheduledTasks 模块注册（LogonType=Interactive 走当前用户，不需要密码；
    # schtasks /SC ONLOGON 会索要 run-as 密码，在无人值守场景会挂住）。
    $ps = (Get-Command powershell.exe).Source
    $action = New-ScheduledTaskAction -Execute $ps `
        -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$PSScriptRoot\kai-jobs-schedule.ps1`"" `
        -WorkingDirectory $repo

    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable `
        -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
        -ExecutionTimeLimit (New-TimeSpan -Minutes 90) `
        -MultipleInstances IgnoreNew

    $principal = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" `
        -LogonType Interactive -RunLevel Limited

    $triggerDaily = New-ScheduledTaskTrigger -Daily -At "09:00"
    $triggerLogon = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
    $triggerRepeat = New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(5) `
        -RepetitionInterval (New-TimeSpan -Hours 3)

    foreach ($spec in @(
            @{ Name = "jobs-daily-0900"; Trigger = $triggerDaily; Desc = "kai-mode 后台 job：每日 09:00 准点" },
            @{ Name = "jobs-catchup-logon"; Trigger = $triggerLogon; Desc = "kai-mode 后台 job：登录后补跑（09:00 之后首次打开应用）" },
            @{ Name = "jobs-catchup-3h"; Trigger = $triggerRepeat; Desc = "kai-mode 后台 job：每 3 小时兜底补跑" })) {
        Register-ScheduledTask -TaskName "$taskRoot\$($spec.Name)" `
            -Action $action -Trigger $spec.Trigger -Settings $settings `
            -Principal $principal -Description $spec.Desc -Force | Out-Null
        Write-Host "已注册 $taskRoot\$($spec.Name)"
    }

    Get-ScheduledTask -TaskPath "\$taskRoot\" -ErrorAction SilentlyContinue |
        Select-Object TaskName, State |
        Format-Table -AutoSize
    Get-ScheduledTaskInfo -TaskName "$taskRoot\jobs-daily-0900" -ErrorAction SilentlyContinue |
        Select-Object NextRunTime, LastRunTime, LastTaskResult |
        Format-List
    Set-SchedulerMode "scheduled"
    Write-SchedLog "计划任务已注册（daily 09:00 / logon / 每3小时）；调度模式=scheduled"
    return
}

# 手动模式闸门：计划任务仍可能被系统唤起，但本脚本直接跳过，不跑任何 job。
# 手动激活走 scripts\kai-jobs-manual.ps1；显式 -Force 仍可强制跑一次。
if ((Get-SchedulerMode) -ne "scheduled" -and -not $Force) {
    Write-SchedLog "manual mode：计划任务触发已跳过（用 scripts\kai-jobs-manual.ps1 手动激活）"
    Write-Host "[schedule] manual mode：跳过定时触发；手动激活用 scripts\kai-jobs-manual.ps1"
    exit 0
}

# 默认：跑一次 catch-up
$python = Resolve-Python
Write-SchedLog "触发 catch-up（Force=$Force）"
Push-Location $repo
try {
    $args2 = @($runner, "catch-up")
    if ($Force) { $args2 += "--force" }
    $out = & $python @args2 2>&1
    $code = $LASTEXITCODE
    foreach ($line in $out) { Write-SchedLog "  $line" }
    Write-SchedLog "catch-up 结束 exit=$code"
} finally {
    Pop-Location
}
exit 0
