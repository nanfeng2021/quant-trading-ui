@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo   Quant Trading Platform
echo ========================================
echo.

set PROJECT_DIR=%~dp0

REM Detect Python
set PYTHON=
python --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON=python
) else (
    python3 --version >nul 2>&1
    if not errorlevel 1 (
        set PYTHON=python3
    ) else (
        echo [ERROR] Python not found. Please install Python 3.8+
        echo Download: https://www.python.org/downloads/
        pause
        exit /b 1
    )
)

echo Using Python: !PYTHON!
!PYTHON! --version
echo.

echo [1/3] Installing backend dependencies...
cd /d "%PROJECT_DIR%backend"
!PYTHON! -m pip install -r requirements.txt -q 2>nul
if errorlevel 1 (
    echo [WARNING] Dependency install may have issues, continuing...
) else (
    echo Dependencies installed
)

echo.
echo [2/3] Starting backend (port 8000)...
start "QuantBackend" cmd /k "cd /d "%PROJECT_DIR%backend" && !PYTHON! -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

timeout /t 3 /nobreak >nul

echo.
echo [3/3] Starting frontend (port 8080)...
start "QuantFrontend" cmd /k "cd /d "%PROJECT_DIR%frontend" && !PYTHON! -m http.server 8080"

timeout /t 2 /nobreak >nul

echo.
echo ========================================
echo   All services started!
echo ========================================
echo.
echo   Dashboard:    http://localhost:8080
echo   API Docs:     http://localhost:8000/docs
echo.
echo   Opening browser...
start http://localhost:8080
echo.
echo   Close the two command windows to stop services
echo.
pause
