@echo off
title ParkSense Dashboard
cd /d "%~dp0"
echo Starting ParkSense on http://127.0.0.1:5000
echo Keep the ESP32 connected on COM8.
echo Close Arduino Serial Monitor before starting this server.
py app.py
pause
