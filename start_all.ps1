param(
    [switch]$SkipWorkers
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

$services = @(
    @{
        Name   = "Backend API (http://127.0.0.1:8000)"
        Script = Join-Path $root "run_backend.ps1"
    },
    @{
        Name   = "Frontend (http://localhost:3000)"
        Script = Join-Path $root "run_frontend.ps1"
    }
)

if (-not $SkipWorkers) {
    $services += @(
        @{
            Name   = "Chat Consumer Worker"
            Script = Join-Path $root "run_worker.ps1"
        },
        @{
            Name   = "Email Notification Worker"
            Script = Join-Path $root "run_email_worker.ps1"
        }
    )
}

Write-Host "===================================================" -ForegroundColor Cyan
Write-Host " Activating Mitra AI Full Stack" -ForegroundColor Cyan
Write-Host "===================================================" -ForegroundColor Cyan

foreach ($svc in $services) {
    if (-not (Test-Path $svc.Script)) {
        Write-Warning "Skipping $($svc.Name): script not found at $($svc.Script)"
        continue
    }

    $proc = Start-Process -FilePath "powershell.exe" `
        -WorkingDirectory $root `
        -ArgumentList @("-NoExit", "-ExecutionPolicy", "Bypass", "-File", $svc.Script) `
        -PassThru

    Write-Host "Started $($svc.Name) [PID: $($proc.Id)]" -ForegroundColor Green
}

Write-Host ""
Write-Host "Website URLs:" -ForegroundColor Yellow
Write-Host "  Frontend : http://localhost:3000"
Write-Host "  Backend  : http://127.0.0.1:8000"
Write-Host "  API Docs : http://127.0.0.1:8000/docs"
