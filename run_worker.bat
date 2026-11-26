@echo off
echo ===================================================
echo Starting IIIT Bhagalpur - Chat Consumer Worker
echo ===================================================
cd /d "%~dp0Backend"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" Chat/worker.py
) else (
    python Chat/worker.py
)
pause
