@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe replay.py %*
if errorlevel 1 pause
