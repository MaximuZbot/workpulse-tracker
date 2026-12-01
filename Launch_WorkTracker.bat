@echo off
title WorkPulse Tracker Launcher
cd /d "%~dp0"

echo [1/3] Checking dependencies...
python -c "import fastapi, uvicorn" 2>nul
if errorlevel 1 (
    echo Installing required packages...
    python -m pip install -r requirements.txt
)

echo [2/3] Starting WorkPulse Background Server on http://127.0.0.1:8765...
start /b python -m uvicorn backend.main:app --host 127.0.0.1 --port 8765

:: Wait for server initialization
timeout /t 2 /nobreak >nul

echo [3/3] Opening WorkPulse Desktop App...
if exist "C:\Program Files\Google\Chrome\Application\chrome.exe" (
    start "" "C:\Program Files\Google\Chrome\Application\chrome.exe" --app=http://127.0.0.1:8765
) else if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" (
    start "" "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" --app=http://127.0.0.1:8765
) else if exist "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" (
    start "" "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --app=http://127.0.0.1:8765
) else (
    start http://127.0.0.1:8765
)

echo.
echo WorkPulse is running live in the background!
echo You can minimize this window. To stop the tracker, run Stop_WorkTracker.bat.
