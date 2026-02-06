@echo off
chcp 65001 >nul
echo ===================================
echo   RPA 系统启动脚本
echo ===================================
echo.

REM 清理端口占用
echo [1/4] 清理端口占用...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8765 ^| findstr LISTENING') do (
    taskkill /F /PID %%a 2>nul
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173 ^| findstr LISTENING') do (
    taskkill /F /PID %%a 2>nul
)
timeout /t 1 /nobreak >nul

REM 检查虚拟环境
echo.
echo [2/4] 检查Python环境...
if not exist "venv\Scripts\python.exe" (
    echo 错误: 虚拟环境不存在，请先运行安装脚本
    pause
    exit /b 1
)

REM 启动Python引擎（后台）
echo.
echo [3/4] 启动Python引擎...
start "RPA Python Engine" cmd /k "venv\Scripts\python.exe -m python_engine.main"
timeout /t 2 /nobreak >nul

REM 启动前端服务
echo.
echo [4/4] 启动前端服务...
echo 请等待服务启动完成...
echo.
npm run dev
