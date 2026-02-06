@echo off
chcp 65001 >nul
echo ==========================================
echo RPA Studio 启动脚本
echo ==========================================
echo.

:: 检查虚拟环境
if not exist "venv\Scripts\python.exe" (
    echo 错误: 虚拟环境不存在
    echo 请先运行: python -m venv venv
    pause
    exit /b 1
)

:: 启动Python后端
echo [1/2] 启动Python后端服务...
start "RPA Python Backend" cmd /k "cd /d %~dp0 && venv\Scripts\python.exe python_engine\main.py"

:: 等待后端启动
timeout /t 2 /nobreak >nul

:: 启动前端
echo [2/2] 启动前端开发服务器...
start "RPA Frontend" cmd /k "cd /d %~dp0 && npm run dev"

echo.
echo ==========================================
echo 服务启动完成!
echo ==========================================
echo.
echo 访问地址:
echo   - 前端界面: http://localhost:5173
echo   - WebSocket: ws://localhost:8765
echo   - HTTP API: http://localhost:8080
echo.
pause
