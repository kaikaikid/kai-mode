' kai-mode memory console launcher (silent)
' Double-clicked from the desktop shortcut. Starts only the console on 127.0.0.1:8891,
' then opens the page. Every other service is switched on inside the page itself.
Option Explicit
Dim sh, here, ps, rc
Set sh = CreateObject("WScript.Shell")
here = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
ps = "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File """ & here & "\start-console.ps1"""
rc = sh.Run(ps, 0, True)
sh.Run "http://127.0.0.1:8891", 1, False
