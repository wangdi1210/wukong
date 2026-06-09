@echo off
chcp 65001 >nul
echo ========================================
echo 职悟空 UI 自动化测试管理台
echo ========================================
echo 正在启动服务...
echo.

REM 检查Python
call python --version >nul 2>&1
if errorlevel 1 (
    echo [错误] 未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

REM 安装依赖（如果不存在）
if not exist "venv" (
    echo 正在创建虚拟环境...
    python -m venv venv
)

call venv\Scripts\activate.bat

echo 正在安装依赖...
pip install -q flask flask-cors

echo.
echo 正在启动 Flask 服务...
echo 访问地址: http://localhost:5000
echo.

cd backend
python app.py

pause
