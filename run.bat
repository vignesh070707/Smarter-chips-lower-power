@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [Setup] Creating Python virtual environment in .venv ...
    where py >nul 2>nul
    if %errorlevel%==0 (
        py -m venv .venv
    ) else (
        python -m venv .venv
    )
    if errorlevel 1 (
        echo [Error] Could not create .venv. Make sure Python 3.10+ is installed.
        pause
        exit /b 1
    )
    echo [Setup] Installing Python packages from requirements.txt ...
    ".venv\Scripts\python.exe" -m pip install --retries 5 --timeout 60 -r requirements.txt
    if errorlevel 1 (
        echo [Error] Package installation failed. Check internet connection and retry.
        pause
        exit /b 1
    )
)

echo [Run] Starting Smarter Chips, Lower Power ...
".venv\Scripts\python.exe" backend\app.py
if errorlevel 1 (
    echo [Error] Application exited with an error.
)
pause
