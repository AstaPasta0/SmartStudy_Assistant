@echo off
setlocal
title SmartStudy AI Assistant
set "PY_CMD="
python --version >nul 2>nul
if %errorlevel% equ 0 (
    set "PY_CMD=python"
) else (
    py -3 --version >nul 2>nul
    if %errorlevel% equ 0 (
        set "PY_CMD=py -3"
    )
)
if "%PY_CMD%"=="" (
    echo [ERROR] Python 3.11+ is not installed or not in PATH.
    echo         Download from https://www.python.org/downloads/ and check "Add python.exe to PATH".
    pause
    exit /b 1
)
%PY_CMD% "%~dp0launch.py" %*
if %errorlevel% neq 0 (
    echo.
    echo [SmartStudy exited with an error. Review messages above.]
    pause
)
