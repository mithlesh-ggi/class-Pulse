@echo off
cd /d "%~dp0..\camera"
call ..\.venv\Scripts\activate.bat
python main.py
pause
