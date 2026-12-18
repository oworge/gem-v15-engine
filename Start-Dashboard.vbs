Set WshShell = CreateObject("WScript.Shell")
WshShell.Run "cmd /c cd /d ""C:\Users\georg\gem-v15-live"" && python app.py", 0
Set WshShell = Nothing
