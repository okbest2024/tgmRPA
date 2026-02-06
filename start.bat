@echo off
chcp 65001 >nul
echo ===================================
echo   RPA Automation Studio 启动脚本
echo ===================================
echo.

REM 步骤0: 先强制关闭占用端口的进程
echo [0/4] 清理占用端口的进程...
echo.

REM 关闭占用 8765 端口的进程
echo   检查端口 8765...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8765 ^| findstr LISTENING') do (
    echo     发现占用进程 PID: %%a，正在终止...
    taskkill /F /PID %%a >nul 2>&1
    echo     已释放端口 8765
)

REM 关闭占用 8080 端口的进程
echo   检查端口 8080...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8080 ^| findstr LISTENING') do (
    echo     发现占用进程 PID: %%a，正在终止...
    taskkill /F /PID %%a >nul 2>&1
    echo     已释放端口 8080
)

REM 关闭占用 5173 端口的进程
echo   检查端口 5173...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :5173 ^| findstr LISTENING') do (
    echo     发现占用进程 PID: %%a，正在终止...
    taskkill /F /PID %%a >nul 2>&1
    echo     已释放端口 5173
)

echo.
echo [OK] 端口清理完成

REM 步骤1: 检查Python环境
echo.
echo [1/4] 检查Python环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到Python，请安装Python 3.8+
    pause
    exit /b 1
)
echo [OK] Python已安装

REM 步骤2: 安装Python依赖
echo.
echo [2/4] 检查Python依赖...
cd python_engine

echo 安装/检查依赖...
pip install -q pyautogui pillow pynput pyperclip pygetwindow websockets aiohttp playwright 2>nul
echo [OK] Python依赖已就绪

cd ..

REM 步骤3: 等待端口完全释放
echo.
echo [3/4] 等待端口完全释放...
timeout /t 2 /nobreak >nul
echo [OK] 准备就绪

REM 步骤4: 启动服务
echo.
echo [4/4] 启动服务...
echo.

echo 启动Python执行引擎...
start "RPA执行引擎" cmd /k "cd /d "%~dp0\python_engine" && python main.py"

echo 等待引擎初始化...
timeout /t 3 /nobreak >nul

echo 启动前端开发服务器...
start "前端开发服务器" cmd /k "cd /d "%~dp0" && npm run dev"

echo.
echo ===================================
echo   服务启动完成！
echo ===================================
echo.
echo 访问地址:
echo   - 前端界面: http://localhost:5173
echo   - Python引擎: http://localhost:8080
echo   - WebSocket: ws://localhost:8765
echo.
echo 请稍等几秒钟，然后在浏览器中访问:
echo http://localhost:5173
echo.
echo 按任意键关闭此窗口（服务将继续在后台运行）
pause >nul
