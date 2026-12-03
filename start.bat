@echo off
rem PrintHelper (desktop) - start script for Windows
rem Double-click to create venv (first run) and launch the app.
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH. Please install Python 3 first.
    pause
    exit /b 1
)

if not exist ".venv" (
    echo [INFO] First run: creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"

python -c "import PySide6" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing dependencies...
    pip install -r requirements.txt
)

echo [INFO] Starting app...
python main.py
if errorlevel 1 echo [ERROR] App exited with an error, see output above.
pause
