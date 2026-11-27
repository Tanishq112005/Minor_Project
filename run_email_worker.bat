@echo off
echo ===================================================
echo Starting IIIT Bhagalpur - Email Notification Worker
echo ===================================================
cd /d "%~dp0Backend"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" email_service/worker.py
) else (
    python email_service/worker.py
)
pause
