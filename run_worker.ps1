Set-Location -Path "$PSScriptRoot\Backend"
if (Test-Path ".\.venv\Scripts\python.exe") {
    Write-Host "Starting Mitra Chat Consumer Worker (.venv)..." -ForegroundColor Cyan
    & ".\.venv\Scripts\python.exe" Chat/worker.py
} else {
    Write-Host "Starting Mitra Chat Consumer Worker..." -ForegroundColor Cyan
    python Chat/worker.py
}
