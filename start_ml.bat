@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
call setup_ml.bat || goto fail

set "MODE=start"
if defined CI set "MODE=serve"
".venv\ml\Scripts\python.exe" main.py %MODE% || goto fail
exit /b 0
:fail
echo Check Python 3.12 x64, dependencies and the error above.
if not defined CI pause
exit /b 1
