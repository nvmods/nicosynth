@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 lancer_local.py
) else (
  python lancer_local.py
)
if errorlevel 1 pause
endlocal
