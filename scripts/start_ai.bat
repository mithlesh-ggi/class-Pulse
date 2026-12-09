@echo off
cd /d "%~dp0..\ai"
call ..\.venv\Scripts\activate.bat
python inference.py
pause
