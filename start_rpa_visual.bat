@echo off
chcp 65001 >nul
echo ==========================================
echo RPA Studio - 可视化元素捕获版
echo ==========================================
echo.

:: 检查虚拟环境
if not exist "venv\Scripts\python.exe" (
    echo [错误] 虚拟环境不存在
    pause
    exit /b 1
)

:: 启动Python后端
echo [1/2] 启动Python后端服务...
start "RPA Python Backend" cmd /k "cd /d %~dp0 && venv\Scripts\python.exe python_engine\main.py"

:: 等待后端启动
timeout /t 3 /nobreak >nul

:: 启动前端
echo [2/2] 启动前端开发服务器...
start "RPA Frontend" cmd /k "cd /d %~dp0 && npm run dev"

echo.
echo ==========================================
echo 启动完成！
echo ==========================================
echo.
echo 请等待服务启动后访问: http://localhost:5173
echo.
echo 可视化捕获功能：
echo   - 红色边框高亮显示元素
echo   - 元素信息标签（如：播放 Button）
echo   - 操作提示窗口
echo   - Ctrl + Shift + 点击 = 捕获
echo.
pause
