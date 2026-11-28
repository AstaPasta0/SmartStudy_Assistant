@echo off
setlocal
title SmartStudy Safe GitHub Sync
set "PY_CMD="
python --version >nul 2>nul
if not errorlevel 1 set "PY_CMD=python"
if defined PY_CMD goto :run
py -3 --version >nul 2>nul
if not errorlevel 1 set "PY_CMD=py -3"
:run
if not defined PY_CMD (
    echo [ERROR] Python 3.11+ is not installed or not in PATH.
    echo         Download from https://www.python.org/downloads/ and check "Add python.exe to PATH".
    pause
    exit /b 1
)
%PY_CMD% "%~dp0git_sync.py" %*
pause
