@echo off
cd /d "%~dp0"
py -3 generateurs\preflight_rc4.py %*
set RC=%ERRORLEVEL%
if not "%RC%"=="0" echo NON LIBERE - consulter rapports\controle_natif_rc4
pause
exit /b %RC%
