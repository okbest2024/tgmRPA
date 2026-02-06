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

:: 等待2秒
ping 127.0.0.1 -n 3 >nul

:: 启动前端（新窗口）
echo [2/2] 启动前端开发服务器...
start "RPA Frontend" cmd /k "cd /d %~dp0 && npm run dev"

echo.
echo ==========================================
echo 启动完成！
echo ==========================================
echo.
echo 请等待服务完全启动后，访问:
echo   前端: http://localhost:5173
echo.
pause
