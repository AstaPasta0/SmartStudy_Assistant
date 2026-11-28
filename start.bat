@echo off
title SmartStudy AI Assistant
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.11+ is not installed or not in PATH.
    pause
    exit /b 1
)
python "%~dp0launch.py" %*
if %errorlevel% neq 0 (
    echo.
    echo [SmartStudy exited with an error. Review messages above.]
    pause
)
