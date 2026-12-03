@echo off
rem Double-click to start A11y Agent. The first time, it installs what the agent needs
rem (a few minutes). It needs Python 3.11 or newer from https://www.python.org/downloads/
rem (check "Add python.exe to PATH" when installing). Close this window to stop the agent.
setlocal
cd /d "%~dp0"
title A11y Agent

set "PY="
set "FIRST_RUN=0"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY (
  set "FIRST_RUN=1"
  py -3 -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1 && set "PY=py -3"
)
if not defined PY (
  python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo A11y Agent needs Python 3.11 or newer, and it isn't installed yet.
  echo Opening python.org: download Python, run the installer, check "Add python.exe to PATH",
  echo then double-click this file again.
  start "" "https://www.python.org/downloads/"
  echo.
  pause
  exit /b 1
)

if "%FIRST_RUN%"=="1" (
  %PY% setup_agent.py --report
) else (
  %PY% setup_agent.py
)
if errorlevel 1 (
  echo.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5001/health', timeout=1)" >nul 2>&1
if not errorlevel 1 (
  echo A11y Agent is already running. Opening the page.
  start "" "%~dp0a11yagent.html"
  exit /b 0
)

echo.
echo Starting A11y Agent.
echo Keep this window open while you use it. Close it to stop the agent.
echo.
start "" "%~dp0a11yagent.html"
".venv\Scripts\python.exe" audit_server.py
echo.
echo A11y Agent has stopped.
pause
