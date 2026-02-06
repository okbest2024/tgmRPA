@echo off
chcp 65001 >nul
echo ==========================================
echo 正在启动 RPA Studio 服务...
echo ==========================================
echo.

:: 检查虚拟环境
if not exist "venv\Scripts\python.exe" (
    echo [错误] 虚拟环境不存在
    pause
    exit /b 1
)

:: 启动Python后端（新窗口）
echo [1/2] 启动Python后端...
start "RPA Python Backend" cmd /k "cd /d %~dp0 && venv\Scripts\python.exe python_engine\main.py"

:: 等待3秒让后端启动
timeout /t 3 /nobreak >nul

:: 启动前端（新窗口）
echo [2/2] 启动前端开发服务器...
start "RPA Frontend" cmd /k "cd /d %~dp0 && npm run dev"

echo.
echo ==========================================
echo 启动命令已执行！
echo ==========================================
echo.
echo 请等待两个窗口都启动完成后：
echo 1. Python后端窗口显示 "RPA 执行引擎启动中..."
echo 2. 前端窗口显示 "Local: http://localhost:5173/"
echo.
echo 然后访问: http://localhost:5173
echo.
pause
