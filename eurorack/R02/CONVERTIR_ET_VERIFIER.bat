@echo off
cd /d "%~dp0"
py -3 convertir_et_verifier.py %*
set RC=%ERRORLEVEL%
pause
exit /b %RC%
