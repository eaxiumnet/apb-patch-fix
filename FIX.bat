@echo off
rem APB Patch Fix launcher. Finds Python 3, then runs fix.py.
rem fix.py asks for admin rights itself and cleans up when you press Enter.
cd /d "%~dp0"

where py >nul 2>&1 && py -3 "%~dp0fix.py" && goto :eof
where python >nul 2>&1 && python "%~dp0fix.py" && goto :eof

echo.
echo Python 3 was not found. It is free and takes one click:
echo   python.org/downloads  -  tick "Add python.exe to PATH", then run FIX.bat again.
echo.
start https://www.python.org/downloads/
pause
