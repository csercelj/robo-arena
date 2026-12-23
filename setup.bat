@echo off
cd /d "%~dp0"
echo Preparing Robo Arena, this takes about a minute...
py -3 -m venv .venv 2>nul || python -m venv .venv
if errorlevel 1 goto failed
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo.
echo Done. Double-click play.bat to fight.
pause
exit /b
:failed
echo.
echo That did not work. Is Python installed? Get it from https://www.python.org
pause
exit /b 1
