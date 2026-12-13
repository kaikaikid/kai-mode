' board_live_ensure.vbs —— 静默确保看板实时服务在跑（端口没响应才启动）。
' 由计划任务在登录后与每 10 分钟调用一次；重复调用不会叠加进程。
Option Explicit
Dim sh, fso, root, py, cmd
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
py = "python"
If fso.FileExists("D:\kaikaikid\agents\Marvis\MarvisAgent\1.60.3800.870\runtime\python311\python.exe") Then
  py = "D:\kaikaikid\agents\Marvis\MarvisAgent\1.60.3800.870\runtime\python311\python.exe"
End If
cmd = """" & py & """ """ & root & "\scripts\board_live.py"" --repo-root """ & root & """ --board kai-mode --port 8791 --ensure --quiet"
sh.CurrentDirectory = root
sh.Run cmd, 0, False
