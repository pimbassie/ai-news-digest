@echo off
REM Launch the Flask UI in a new window and open default browser
cd /d "%~dp0"
start "Digest UI" python "%~dp0web.py"
timeout /t 1 /nobreak > nul
start "" "http://127.0.0.1:5000"
exit
