@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe play.py
if errorlevel 1 pause
