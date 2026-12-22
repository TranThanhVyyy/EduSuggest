# EduSuggest-UTE Official System Status Verification Script
$ErrorActionPreference = "SilentlyContinue"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $ProjectRoot "backend"

Write-Host "=== 1. PostgreSQL (EduSuggest) ==="
$pgUp = docker inspect -f "{{.State.Running}}" pg 2>$null
Write-Host "Docker pg running: $pgUp"
if ($pgUp -eq "true") {
    $dbInfo = docker exec pg psql -U postgres -d EduSuggest -t -A -c "SELECT current_database(), (SELECT version_num FROM alembic_version LIMIT 1), (SELECT count(*) FROM pg_tables WHERE schemaname='public');"
    Write-Host "DB / Revision / Tables: $dbInfo"
}

Write-Host "`n=== 2. Backend (http://127.0.0.1:8000) ==="
try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 5
    $cap = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/commerce/capabilities" -TimeoutSec 5
    Write-Host "Health: $($health.status) | marketplaceEnabled=$($cap.marketplaceEnabled) | paymentMode=$($cap.paymentMode) | vnpaySandbox=$($cap.vnpaySandboxEnabled)"
} catch {
    Write-Host "Backend UNREACHABLE: $($_.Exception.Message)"
}

Write-Host "`n=== 3. Frontend (http://localhost:5173) ==="
try {
    $fe = (Invoke-WebRequest -Uri "http://localhost:5173/" -UseBasicParsing -TimeoutSec 5).StatusCode
    Write-Host "Frontend HTTP: $fe"
} catch {
    Write-Host "Frontend UNREACHABLE: $($_.Exception.Message)"
}

Write-Host "`n=== 4. Assignment Worker (prod-assignment-worker-01) ==="
$workers = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
    Where-Object { $_.CommandLine -like '*run_assignment_worker.py*' -and $_.CommandLine -like '*--allow-production-database*' }
if ($workers) {
    foreach ($w in $workers) {
        Write-Host "Worker RUNNING: PID=$($w.ProcessId) Started=$($w.CreationDate)"
    }
} else {
    Write-Host "Worker STOPPED"
}
$logFile = Join-Path $BackendDir "logs\prod-assignment-worker\prod-assignment-worker-01.jsonl"
if (Test-Path $logFile) {
    $lastLine = Get-Content $logFile -Tail 1
    Write-Host "Last Heartbeat: $lastLine"
}
