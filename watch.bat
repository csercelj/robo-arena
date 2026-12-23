@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe play.py --watch
if errorlevel 1 pause
