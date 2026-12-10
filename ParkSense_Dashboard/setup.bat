@echo off
title ParkSense Setup
echo ======================================
echo   ParkSense Dashboard - First Setup
echo ======================================
py -m pip install --upgrade pip
if errorlevel 1 goto failed
py -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo.
echo Setup complete. Run start.bat to launch.
pause
exit /b 0
:failed
echo.
echo Setup failed. Check that Python is installed and available as "py".
pause
exit /b 1
