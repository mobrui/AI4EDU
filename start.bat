@echo off
setlocal
cd /d "%~dp0"
if defined ZHIJING_PY goto run
if exist ".venv-web\Scripts\python.exe" (
 set "ZHIJING_PY=%CD%\.venv-web\Scripts\python.exe"
 goto run
)
set "ZHIJING_PY=python"
:run
"%ZHIJING_PY%" -X utf8 scripts\restore.py
if errorlevel 1 goto failed
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0stage7\launch.ps1" %*
if not errorlevel 1 exit /b 0
:failed
echo See docs/deployment.md and docs/data.md
if not defined ZHIJING_NO_PAUSE pause
exit /b 1
