@echo off
title PLANTBOT Diagnostic Station
cd /d "%~dp0"

:: 1. Stop any old receiver, OLED pusher, or Streamlit processes
taskkill /f /im python.exe /fi "WINDOWTITLE eq PLANTBOT_RECEIVER*" >nul 2>&1
taskkill /f /im pythonw.exe >nul 2>&1
taskkill /f /im streamlit.exe >nul 2>&1

:: 2. Launch receiver and OLED telemetry pusher silently in background
start "PLANTBOT_RECEIVER" /B python receiver.py
start "" /B pythonw push_telemetry.py

:: 3. Launch Streamlit dashboard
start /B python -m streamlit run dashboard.py --server.headless=true --server.address=127.0.0.1 --server.port=8501

:: 4. Wait 3 seconds and open app window
timeout /t 3 /nobreak >nul
start chrome --app=http://127.0.0.1:8501
exit
