@echo off
setlocal
cd /d "%~dp0"
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" main.py %*
if errorlevel 1 (
  echo Reconciliation failed. Check Python, requirements.txt and the execution log.
  pause
  exit /b 1
)
echo Verified. See the output directory or your chosen destination.
pause
