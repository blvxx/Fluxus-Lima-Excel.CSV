@echo off
setlocal
cd /d "%~dp0"

set "PYTHON_CMD="
py -3 --version >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=py -3"

if not defined PYTHON_CMD (
    python --version >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"
)

if not defined PYTHON_CMD (
    echo Python 3.11 or newer was not found.
    echo Install Python 3.11+ from https://www.python.org/downloads/windows/
    echo Make sure the Python launcher or PATH option is enabled.
    pause
    exit /b 1
)

%PYTHON_CMD% -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 (
    echo Fluxus Lima requires Python 3.11 or newer.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating a local Python environment...
    %PYTHON_CMD% -m venv .venv
    if errorlevel 1 (
        echo Could not create the local environment.
        pause
        exit /b 1
    )
)

echo Installing or updating Fluxus Lima in the local environment...
".venv\Scripts\python.exe" -m pip install .
if errorlevel 1 (
    echo Installation failed. Check your internet connection and try again.
    pause
    exit /b 1
)

echo.
echo Starting Fluxus Lima. Keep this window open while you use the app.
".venv\Scripts\python.exe" -m fluxus_lima.webapp
if errorlevel 1 (
    echo Fluxus Lima stopped with an error.
    pause
)
endlocal
