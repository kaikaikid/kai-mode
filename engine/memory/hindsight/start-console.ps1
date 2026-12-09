# kai-mode 记忆控制台 —— 单一入口
#
# 只做一件事：确保 127.0.0.1:8891 的控制台在跑，然后交给页面。
# 嵌入后端 (8899) / 嵌入代理 (8890) / Hindsight API (8888) / 审阅 UI (8889)
# 一律在页面里逐个开关，这里不替用户做主，避免一开机就吃显存。
#
# 由桌面快捷方式「记忆控制台」调用，也可以直接：
#   powershell -NoProfile -ExecutionPolicy Bypass -File start-console.ps1

$ErrorActionPreference = 'SilentlyContinue'
$ConsolePort = 8891
$Here = $PSScriptRoot
$Py = 'C:\Users\Administrator\AppData\Local\Programs\Python\Python312\pythonw.exe'
$ConsolePy = Join-Path $Here 'memory_console.py'

function Test-Listening([int]$port) {
    return [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}

if (-not (Test-Listening $ConsolePort)) {
    # 兜底也不能落进 agent 私有 runtime（...\runtime\python311\pythonw.exe，带版本号，
    # 宿主一升级就失效）；只接受非 Marvis 私有路径的候选。
    if (-not (Test-Path $Py)) {
        $cand = @(Get-Command pythonw.exe -All -ErrorAction SilentlyContinue) |
            Where-Object { $_.Source -notmatch 'Marvis|marvis|[\\/]runtime[\\/]python' } |
            Select-Object -First 1
        if ($cand) { $Py = $cand.Source } else { exit 1 }
    }
    Start-Process -FilePath $Py -ArgumentList $ConsolePy -WorkingDirectory $Here -WindowStyle Hidden
    for ($i = 0; $i -lt 80; $i++) {
        if (Test-Listening $ConsolePort) { break }
        Start-Sleep -Milliseconds 250
    }
}

exit 0
