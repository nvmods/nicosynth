@echo off
cd /d "%~dp0"
python import_sources.py --upgrade --erc
pause
