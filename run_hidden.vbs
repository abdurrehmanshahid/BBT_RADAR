Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
root = fso.GetParentFolderName(WScript.ScriptFullName)
shell.Run "cmd /c """ & root & "\run.bat"" >> """ & root & "\logs\server.log"" 2>&1", 0, False

