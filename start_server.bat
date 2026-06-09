@echo off
chcp 65001 >nul
title 职悟空 - UI自动化测试管理台

echo.
echo [职悟空] UI自动化测试管理台
echo [职悟空] 访问地址: http://localhost:5000
echo.

set PROJECT_DIR=D:\WorkBuddy\知识库\职悟空\ui_auto_test
set PYTHON_PATH=D:\Users\wang.di\AppData\Local\Programs\Python\Python311\python.exe

echo [职悟空] 项目目录: %PROJECT_DIR%
echo [职悟空] Python路径: %PYTHON_PATH%
echo.

if not exist "%PROJECT_DIR%" (
    echo [ERROR] 项目目录不存在: %PROJECT_DIR%
    pause
    exit /b 1
)

if not exist "%PYTHON_PATH%" (
    echo [ERROR] Python未找到: %PYTHON_PATH%
    pause
    exit /b 1
)

cd /d "%PROJECT_DIR%"

echo [职悟空] 启动服务中...
start "" "http://localhost:5000"

"%PYTHON_PATH%" backend\app.py

echo [职悟空] 服务已停止
pause
exit /b 0
