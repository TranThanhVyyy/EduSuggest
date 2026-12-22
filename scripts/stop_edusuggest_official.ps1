# EduSuggest-UTE Official Graceful Stop Script (Does NOT touch PostgreSQL data)
$ErrorActionPreference = "SilentlyContinue"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $ProjectRoot "backend"

Write-Host "Stopping Assignment Worker..."
$stopWorker = Join-Path $BackendDir "scripts\prod_assignment_worker_stop.ps1"
if (Test-Path $stopWorker) { & $stopWorker }
Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
    Where-Object { $_.CommandLine -like '*run_assignment_worker.py*' -and $_.CommandLine -like '*--allow-production-database*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

Write-Host "Stopping Backend (port 8000)..."
(Get-NetTCPConnection -LocalPort 8000 -State Listen).OwningProcess | Sort-Object -Unique |
    ForEach-Object { if ($_ -gt 0) { Stop-Process -Id $_ -Force } }

Write-Host "Stopping Frontend (port 5173)..."
(Get-NetTCPConnection -LocalPort 5173 -State Listen).OwningProcess | Sort-Object -Unique |
    ForEach-Object { if ($_ -gt 0) { Stop-Process -Id $_ -Force } }

Write-Host "All EduSuggest-UTE application processes stopped cleanly."
