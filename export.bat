@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if "%~1"=="" goto help
call setup_ml.bat || goto fail
".venv\ml\Scripts\python.exe" -m ml_service.snapshot "%~f1" "ml_service\local\export-%RANDOM%-%RANDOM%.csv" || goto fail
echo Import the new local CSV in the forecast panel.
pause
exit /b 0
:help
echo Drag a separate SQLite snapshot onto export.bat.
:fail
pause
exit /b 1
