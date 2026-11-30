@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 -m venv .venv
    ) else (
        python -m venv .venv
    )
    if errorlevel 1 goto setup_failed
)

".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 goto python_version_failed

if not exist ".venv\Scripts\fluxus-lima.exe" (
    ".venv\Scripts\python.exe" -m pip install .
    if errorlevel 1 goto setup_failed
)

".venv\Scripts\fluxus-lima.exe" gui
if errorlevel 1 goto launch_failed
exit /b 0

:python_version_failed
echo Fluxus Lima requires Python 3.11 or newer.
echo Install Python 3.11+ and run this file again.
pause
exit /b 1

:setup_failed
echo Setup failed. Check your Python installation and internet connection, then try again.
pause
exit /b 1

:launch_failed
echo Fluxus Lima could not start. Check whether local port 8765 is already in use.
pause
exit /b 1
