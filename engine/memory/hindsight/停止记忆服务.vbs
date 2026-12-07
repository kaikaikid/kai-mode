' Double-click entry: stops the kai-mode memory stack with NO console window.
' Window style 0 = hidden, False = do not wait. The work happens in start-memory.ps1 -Stop.
Option Explicit
Dim sh, fso, here, ps1
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
here = fso.GetParentFolderName(WScript.ScriptFullName)
ps1 = here & "\start-memory.ps1"
sh.Run "powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File """ & ps1 & """ -Stop", 0, False
