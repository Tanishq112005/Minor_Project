Set-Location -Path "$PSScriptRoot\Backend"
if (Test-Path ".\.venv\Scripts\python.exe") {
    Write-Host "Starting Mitra Email Notification Worker (.venv)..." -ForegroundColor Cyan
    & ".\.venv\Scripts\python.exe" email_service/worker.py
} else {
    Write-Host "Starting Mitra Email Notification Worker..." -ForegroundColor Cyan
    python email_service/worker.py
}
