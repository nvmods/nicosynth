@echo off
cd /d "%~dp0"
start "" http://localhost:8766
py -3 -m http.server 8766 2>nul || python -m http.server 8766
pause
