' board_live_ensure.vbs —— 静默确保看板实时服务在跑（端口没响应才启动）。
' 由计划任务在登录后与每 10 分钟调用一次；重复调用不会叠加进程。
Option Explicit
Dim sh, fso, root, py, cmd
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(fso.GetParentFolderName(WScript.ScriptFullName))
' 解释器红线：只用用户自己的系统 Python，禁止用宿主 Agent 自带的私有 runtime。
' 那个 runtime 带版本号、宿主一升级就失效，也不是用户环境。
' 解析顺序：KAI_PYTHON → 常见系统安装位置 → PATH 里的 python。
py = ""
Dim kaiPy, cands, i
kaiPy = sh.ExpandEnvironmentStrings("%KAI_PYTHON%")
If kaiPy <> "%KAI_PYTHON%" Then
  If fso.FileExists(kaiPy) Then py = kaiPy
End If
If py = "" Then
  cands = Array( _
    sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python312\python.exe", _
    sh.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\Programs\Python\Python311\python.exe", _
    "C:\Python312\python.exe", _
    "C:\Python311\python.exe", _
    "C:\Program Files\Python312\python.exe" )
  For i = 0 To UBound(cands)
    If fso.FileExists(cands(i)) Then
      py = cands(i)
      Exit For
    End If
  Next
End If
If py = "" Then py = "python"
cmd = """" & py & """ """ & root & "\scripts\board_live.py"" --repo-root """ & root & """ --board kai-mode --port 8791 --ensure --quiet"
sh.CurrentDirectory = root
sh.Run cmd, 0, False
