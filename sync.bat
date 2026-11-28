@echo off
title SmartStudy Safe GitHub Sync
where python >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.11+ is not installed or not in PATH.
    pause
    exit /b 1
)
python "%~dp0git_sync.py" %*
pause
