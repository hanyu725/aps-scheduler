@echo off
chcp 65001 >nul
title APS 排产系统一键启动

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未检测到 Python，请先安装 Python 3.9+ 并加入 PATH
    pause
    exit /b 1
)

cd /d %~dp0

REM 安装后端依赖
echo [1/3] 安装后端依赖...
pip install -r backend/requirements.txt
if errorlevel 1 (
    echo [警告] 依赖安装失败，尝试继续启动
)

REM 启动后端
echo [2/3] 启动后端服务 (端口 58089)...
start "APS Backend" python backend/main.py

REM 等待后端就绪
timeout /t 2 >nul

REM 启动前端
echo [3/3] 安装并启动前端 (端口 5173)...
cd frontend
call npm install
call npm run dev

echo.
echo ============================================
echo  APS 排产系统已启动
echo  后端:  http://localhost:58089
echo  前端:  http://localhost:5173
echo  健康检查: http://localhost:58089/api/health
echo ============================================
pause
