@echo off
rem PrintHelper (desktop) - build script for Windows
rem Output: dist\print_helper\ (app executable inside)
cd /d "%~dp0"

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python not found in PATH. Please install Python 3 first.
    pause
    exit /b 1
)

if not exist ".venv" (
    echo [INFO] Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
)
call ".venv\Scripts\activate.bat"

python -c "import PyInstaller" >nul 2>&1
if errorlevel 1 (
    echo [INFO] Installing dependencies...
    pip install -r requirements.txt pyinstaller
)

echo [INFO] Building (first run takes a few minutes)...
pyinstaller print_helper.spec --noconfirm --clean
if errorlevel 1 (
    echo [ERROR] Build failed, see output above.
    pause
    exit /b 1
)

echo.
echo [OK] Build finished: dist\print_helper\
pause
