@echo off
rem Double-click to start the A11y Agent server and open a11yagent.html.
rem Close this window to stop the server.
setlocal
cd /d "%~dp0"
title A11y Agent

if not exist ".venv\Scripts\python.exe" (
  echo Can't find the .venv folder in %CD%.
  echo Follow "Getting started for PC.md" to set it up, then try again.
  echo.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5001/health', timeout=1)" >nul 2>&1
if not errorlevel 1 (
  echo The A11y Agent server is already running. Opening the page.
  start "" "%~dp0a11yagent.html"
  exit /b 0
)

echo Starting the A11y Agent.
echo Keep this window open while you use it. Close it to stop the agent.
echo.
start "" "%~dp0a11yagent.html"
".venv\Scripts\python.exe" audit_server.py
echo.
echo The A11y Agent has stopped.
pause
