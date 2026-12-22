<#
.SYNOPSIS
    Unified startup script for EduSuggest-UTE (PostgreSQL check + Backend 8000 + Assignment Worker + Frontend 5173).
    Safe to run after system reboot. Does NOT touch .env or database schema.
#>
$ErrorActionPreference = "Stop"
$RootDir = $PSScriptRoot
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"

Write-Host "=== EDUSUGGEST-UTE STARTUP ===" -ForegroundColor Cyan

# 1. Ensure PostgreSQL container 'pg' is running
$pgRunning = docker ps --filter "name=^pg$" --format "{{.Names}}"
if ($pgRunning -ne "pg") {
    Write-Host "[1/4] Starting PostgreSQL container 'pg'..."
    docker start pg | Out-Null
    Start-Sleep -Seconds 3
} else {
    Write-Host "[1/4] PostgreSQL container 'pg' is UP."
}

# 2. Stop stale listeners on 8000 / 5173 before clean start
foreach ($port in @(8000, 5173)) {
    $pids = (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue).OwningProcess | Sort-Object -Unique
    foreach ($p in $pids) {
        if ($p -and $p -gt 0) { Stop-Process -Id $p -Force -ErrorAction SilentlyContinue }
    }
}
Start-Sleep -Seconds 1

# 3. Start Backend API (port 8000) with VNPAY Sandbox + ALLOW_SANDBOX_RETURN_SETTLEMENT=True
Write-Host "[2/4] Starting Backend API on http://127.0.0.1:8000 ..."
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$BackendDir\scripts\start_production_with_vnpay_sandbox.ps1`"" -WorkingDirectory $BackendDir

# 4. Start Production Assignment Worker (prod-assignment-worker-01)
Write-Host "[3/4] Starting Assignment Worker (prod-assignment-worker-01)..."
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$BackendDir\scripts\prod_assignment_worker_start.ps1`"", "-WorkerId", "prod-assignment-worker-01", "-PollInterval", "5", "-LeaseSeconds", "60" -WorkingDirectory $BackendDir

# 5. Start Frontend Vite dev server (port 5173)
Write-Host "[4/4] Starting Frontend on http://localhost:5173 ..."
Start-Process powershell -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", "npm run dev -- --host 127.0.0.1 --port 5173" -WorkingDirectory $FrontendDir

Write-Host "All EduSuggest-UTE services launched! Open http://localhost:5173" -ForegroundColor Green
