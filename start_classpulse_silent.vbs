Set WshShell = CreateObject("WScript.Shell")
ProjectDir = "C:\Users\mk546_nefv2dt\OneDrive\Desktop\ClassPulse"

' Start Backend silently (0 = hidden window)
WshShell.Run "cmd /c cd /d """ & ProjectDir & """ && scripts\start_backend.bat", 0, False

' Wait 3 seconds for FastAPI to initialize, then start Frontend silently
WScript.Sleep 3000
WshShell.Run "cmd /c cd /d """ & ProjectDir & """ && scripts\start_frontend.bat", 0, False

' Wait 4 seconds for Vite to start, then open ClassPulse in browser
WScript.Sleep 4000
WshShell.Run "http://localhost:5173", 1, False
