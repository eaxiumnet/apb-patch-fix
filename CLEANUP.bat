@echo off
rem Removes the fix: hosts line + stops the proxy. Safe to run any time.
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0cleanup.ps1"
echo.
echo Done. APB will now use the normal servers again.
pause
