@echo off
setlocal
title SmartStudy Cloud - GitHub Sync
set "PY_CMD="
python --version >nul 2>nul
if not errorlevel 1 set "PY_CMD=python"
if defined PY_CMD goto :run
py -3 --version >nul 2>nul
if not errorlevel 1 set "PY_CMD=py -3"
:run
if not defined PY_CMD (
    echo [ERROR] Python 3.10+ is not installed or not in PATH.
    echo         Download from https://www.python.org/downloads/ and check "Add python.exe to PATH".
    if "%~1"=="" pause
    exit /b 1
)
%PY_CMD% "%~dp0git_sync.py" %*
set "EXIT_CODE=%ERRORLEVEL%"
if "%~1"=="" pause
exit /b %EXIT_CODE%
