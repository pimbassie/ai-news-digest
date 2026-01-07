@echo off
REM Quick dry-run: bypass AMS guard and show digest without sending email
cd /d "%~dp0"
set STRICT_AMS_0900=0
python "%~dp0digest.py" --force --dry-run
pause
