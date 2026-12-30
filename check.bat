@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
call setup_ml.bat || goto fail
".venv\ml\Scripts\python.exe" main.py init || goto fail
".venv\ml\Scripts\python.exe" verify.py --full || goto fail
".venv\ml\Scripts\python.exe" verify_models.py ml_service/models || goto fail
echo Checks complete.
if not defined CI pause
exit /b 0
:fail
echo Check Python 3.12 x64, dependencies and the error above.
if not defined CI pause
exit /b 1
