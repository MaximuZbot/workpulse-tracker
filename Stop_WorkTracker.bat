@echo off
title Stop WorkPulse Tracker
echo Stopping WorkPulse Tracker background service...

powershell -Command "Get-NetTCPConnection -LocalPort 8765 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }"

echo WorkPulse service has been stopped.
timeout /t 2 >nul
