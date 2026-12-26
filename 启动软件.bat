@echo off
setlocal
cd /d "%~dp0"
set PYTHONDONTWRITEBYTECODE=1
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -B main.py
) else (
    python -B main.py
)
if errorlevel 1 (
    echo Startup failed. See README.md for installation instructions.
    pause
    exit /b 1
)
