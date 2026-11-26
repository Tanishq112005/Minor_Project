Set-Location -Path "$PSScriptRoot\Backend"
if (Test-Path ".\.venv\Scripts\uvicorn.exe") {
    Write-Host "Starting Mitra AI Backend with Uvicorn (.venv)..." -ForegroundColor Cyan
    & ".\.venv\Scripts\uvicorn.exe" main:app --reload --host 127.0.0.1 --port 8000
} else {
    Write-Host "Starting Mitra AI Backend with system Uvicorn..." -ForegroundColor Cyan
    uvicorn main:app --reload --host 127.0.0.1 --port 8000
}
