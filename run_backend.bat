@echo off
echo ===================================================
echo Starting IIIT Bhagalpur - Mitra AI Backend Server
echo ===================================================
cd /d "%~dp0Backend"
if exist ".venv\Scripts\uvicorn.exe" (
    ".venv\Scripts\uvicorn.exe" main:app --reload --host 127.0.0.1 --port 8000
) else (
    uvicorn main:app --reload --host 127.0.0.1 --port 8000
)
pause
