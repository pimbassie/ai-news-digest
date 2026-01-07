@echo off
REM Quick generate: bypass AMS guard and generate digest to data/last_digest.md (no SMTP)
cd /d "%~dp0"
set STRICT_AMS_0900=0
python "%~dp0digest.py" --force
pause
