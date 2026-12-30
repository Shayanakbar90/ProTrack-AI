@echo off
cd /d "%~dp0"
py -3.12 -V >nul 2>&1
if not errorlevel 1 (
  py -3.12 -S app.py --open
  goto end
)
py -3 -V >nul 2>&1
if not errorlevel 1 (
  py -3 -S app.py --open
  goto end
)
python -S app.py --open
:end
pause
