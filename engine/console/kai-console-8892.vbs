' kai-console-8892.vbs -- 自启动件：把中控台只读聚合服务（127.0.0.1:8892）拉起来。
'
' 为什么用 vbs：要的是"没有黑窗口、开机自动、反复调用不叠加"。
'   * 不写死解释器路径：先认 PATH 上的系统 python.exe，再退 py.exe -3。
'     宿主私有 runtime 的路径一律不写进仓（仓里只留"用系统解释器"这个口径）。
'   * --ensure 保证幂等：端口活着就退出 0，开机自启和手工点都不会叠进程。
'   * 日志写仓外的数据目录（%LOCALAPPDATA%\kai-mode\logs），仓内不存运行数据。

Option Explicit

Dim fso, sh, here, repoRoot, logDir, logFile, py, cmd
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")

' 本文件在 engine\console\，仓根是上溯两级
here = fso.GetParentFolderName(WScript.ScriptFullName)
repoRoot = fso.GetParentFolderName(fso.GetParentFolderName(here))

If Not fso.FileExists(fso.BuildPath(here, "server.py")) Then
    WScript.Quit 2
End If

logDir = sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\kai-mode\logs"
If Not fso.FolderExists(logDir) Then fso.CreateFolder logDir
logFile = fso.BuildPath(logDir, "console-8892.log")

' 解释器选择：KAI_PYTHON 指定 > 用户装的标准 Python 312/311 > py.exe -3 > PATH 上的 python.exe。
' 顺序要紧：PATH 上的 python 可能是宿主私有 runtime，会话一停进程就被带走，这服务必须落在系统解释器上。
py = ""
Dim cand, cands
cands = Array( _
    sh.ExpandEnvironmentStrings("%KAI_PYTHON%"), _
    sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python312\python.exe", _
    sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python311\python.exe", _
    "C:\Python312\python.exe", _
    "C:\Program Files\Python312\python.exe")
For Each cand In cands
    If py = "" And InStr(cand, "%") = 0 Then
        If fso.FileExists(cand) Then py = """" & cand & """"
    End If
Next
If py = "" Then
    If sh.Run("cmd /c where py.exe >nul 2>nul", 0, True) = 0 Then py = "py.exe -3"
End If
If py = "" Then
    If sh.Run("cmd /c where python.exe >nul 2>nul", 0, True) = 0 Then py = "python.exe"
End If
If py = "" Then WScript.Quit 3

cmd = "cmd /c cd /d """ & repoRoot & """ && " & py & " """ & _
      fso.BuildPath(here, "server.py") & """ --ensure --quiet >> """ & logFile & """ 2>&1"
sh.Run cmd, 0, False
