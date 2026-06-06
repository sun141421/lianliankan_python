@echo off
chcp 65001 >nul

echo ===== build =====

if not exist "venv\Scripts\pip.exe" (
    echo [ERROR] venv not found: python -m venv venv
    pause
    exit /b 1
)

venv\Scripts\pip show pyinstaller >nul 2>&1
if errorlevel 1 (
    echo [INFO] installing pyinstaller...
    venv\Scripts\pip install pyinstaller
)

if exist "build" rmdir /s /q build
if exist "dist" rmdir /s /q dist

echo [INFO] building...
venv\Scripts\pyinstaller --onefile --windowed --name "lianliankan" game.py

if errorlevel 1 (
    echo.
    echo [ERROR] build failed
    pause
    exit /b 1
)

echo.
echo [OK] dist\lianliankan.exe
dir /b dist\*.exe
echo.
pause
