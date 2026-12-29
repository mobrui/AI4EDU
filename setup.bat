@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-web\Scripts\python.exe" py -3.12 -m venv .venv-web
if not exist ".venv-web\Scripts\python.exe" goto fail
if not exist ".venv-know\Scripts\python.exe" py -3.9 -m venv .venv-know
if not exist ".venv-know\Scripts\python.exe" goto fail
".venv-web\Scripts\python.exe" -m pip install -r requirements.txt || goto fail
".venv-know\Scripts\python.exe" -m pip install -r requirements-model.txt || goto fail
echo Ready. Run start.bat.
exit /b 0
:fail
echo Setup failed. See docs/deployment.md
if not defined ZHIJING_NO_PAUSE pause
exit /b 1
