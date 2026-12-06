@echo off
setlocal
cd /d "%~dp0.."
python generateurs\gen_csv.py || exit /b 1
python generateurs\gen_firmware.py || exit /b 1
python generateurs\boards.py || exit /b 1
python generateurs\bom_rc1.py || exit /b 1
python tests\test_hardware_rc1.py || exit /b 1
python generateurs\validate_kicad.py --root . || exit /b 1
echo Schémas et BOM regeneres. Tests firmware hote: utiliser WSL avec g++ et bash.
echo ATTENTION: RC1 prototype, non validee pour fabrication.
exit /b 0
