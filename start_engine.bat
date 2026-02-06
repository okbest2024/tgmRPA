@echo off
chcp 65001 >nul
echo ===================================
echo   RPA Python 引擎启动脚本
echo ===================================
echo.

REM 先强制关闭占用端口的进程
echo [1/3] 清理占用端口的进程...
echo.

REM 查找并关闭占用 8765 端口的进程
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8765 ^| findstr LISTENING') do (
    echo   发现占用端口 8765 的进程 PID: %%a
    taskkill /F /PID %%a 2>nul
    echo   已终止进程 %%a
)

REM 查找并关闭占用 8080 端口的进程
for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8080 ^| findstr LISTENING') do (
    echo   发现占用端口 8080 的进程 PID: %%a
    taskkill /F /PID %%a 2>nul
    echo   已终止进程 %%a
)

echo.
echo [2/3] 等待端口释放...
timeout /t 1 /nobreak >nul

echo.
echo [3/3] 启动 Python 引擎...
cd /d "%~dp0\python_engine"
python main.py

echo.
echo 引擎已停止运行。
pause
