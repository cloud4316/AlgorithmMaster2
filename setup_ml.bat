@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
if exist ".venv\ml\Scripts\python.exe" goto setup
py -3.12 -m venv .venv\ml
if not errorlevel 1 goto setup
python -c "import sys; sys.exit(sys.version_info[:2] != (3,12))" || exit /b 1
python -m venv .venv\ml || exit /b 1
:setup
set "P=.venv\ml\Scripts\python.exe"
"%P%" -c "import sys; sys.exit(sys.version_info[:2] != (3,12) or sys.maxsize < 2**32)" || exit /b 1
if exist ".venv\ml\v2.ready" goto check
if exist "winwheels\*.whl" (
 "%P%" -m pip install --no-index --find-links winwheels --require-hashes -r windows.lock || exit /b 1
) else (
 "%P%" -m pip install -r requirements_ml.txt || exit /b 1
)
:check
"%P%" -m pip check || exit /b 1
"%P%" prepare.py || exit /b 1
"%P%" main.py check || exit /b 1
echo ready > ".venv\ml\v2.ready"
exit /b 0
