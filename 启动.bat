@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo   量化交易平台 - Quant Trading UI
echo ========================================
echo.

set PROJECT_DIR=%~dp0

REM 检测 Python 命令
set PYTHON=
python --version >nul 2>&1
if not errorlevel 1 (
    set PYTHON=python
) else (
    python3 --version >nul 2>&1
    if not errorlevel 1 (
        set PYTHON=python3
    ) else (
        echo [错误] 未找到 Python，请安装 Python 3.8+
        echo 下载: https://www.python.org/downloads/
        pause
        exit /b 1
    )
)

echo 使用 Python: !PYTHON!
!PYTHON! --version
echo.

echo [1/3] 安装后端依赖...
cd /d "%PROJECT_DIR%backend"
!PYTHON! -m pip install -r requirements.txt -q 2>nul
if errorlevel 1 (
    echo [警告] 依赖安装可能有问题，尝试继续...
) else (
    echo 依赖安装完成
)

echo.
echo [2/3] 启动后端 (端口 8000)...
start "QuantBackend" cmd /k "cd /d "%PROJECT_DIR%backend" && !PYTHON! -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

timeout /t 3 /nobreak >nul

echo.
echo [3/3] 启动前端 (端口 8080)...
start "QuantFrontend" cmd /k "cd /d "%PROJECT_DIR%frontend" && !PYTHON! -m http.server 8080"

timeout /t 2 /nobreak >nul

echo.
echo ========================================
echo   服务已启动！
echo ========================================
echo.
echo   仪表板:    http://localhost:8080
echo   API文档:   http://localhost:8000/docs
echo.
echo   正在打开浏览器...
start http://localhost:8080
echo.
echo   关闭两个命令行窗口即可停止服务
echo.
pause
