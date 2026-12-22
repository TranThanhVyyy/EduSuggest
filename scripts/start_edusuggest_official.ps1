# EduSuggest-UTE Official Unified Startup Script (Zero hardcoded secrets, never modifies .env)
param(
    [switch]$SkipFrontend,
    [switch]$SkipWorker
)
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $ProjectRoot "backend"
$FrontendDir = Join-Path $ProjectRoot "frontend"
$LogDir = Join-Path $BackendDir "logs\official-runtime"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

Write-Host "[1/4] Checking PostgreSQL Docker container 'pg'..."
$pgState = (docker inspect -f "{{.State.Running}}" pg 2>$null)
if ($pgState -ne "true") {
    docker start pg | Out-Null
    Start-Sleep -Seconds 2
}

Write-Host "[2/4] Starting Official Backend (127.0.0.1:8000) with Marketplace Sandbox + Auto-Assignment flags..."
$oldBe = (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue).OwningProcess | Sort-Object -Unique
foreach ($p in $oldBe) { if ($p -and $p -gt 0) { Stop-Process -Id $p -Force -ErrorAction SilentlyContinue } }
Start-Sleep -Milliseconds 600

$beLauncher = Join-Path $LogDir "_launch_backend.ps1"
@"
Set-Location '$BackendDir'
if (Test-Path '.env.vnpay-staging') {
  Get-Content '.env.vnpay-staging' | ForEach-Object {
    `$line = `$_.Trim()
    if (`$line -and -not `$line.StartsWith('#') -and `$line.Contains('=')) {
      `$idx = `$line.IndexOf('=')
      `$k = `$line.Substring(0, `$idx).Trim()
      `$v = `$line.Substring(`$idx + 1).Trim().Trim('"').Trim("'")
      [System.Environment]::SetEnvironmentVariable(`$k, `$v, 'Process')
    }
  }
}
`$env:DEBUG = 'False'
`$env:PAYMENT_MODE = 'SANDBOX'
`$env:ALLOW_PRODUCTION_VNPAY_SANDBOX = 'True'
`$env:MOCK_PAYMENT_ENABLED = 'False'
`$env:PAYMENT_RECONCILIATION_WORKER_ENABLED = 'False'
`$env:AUTO_ASSIGNMENT_WORKFLOW_ENABLED = 'True'
`$env:AUTO_ASSIGNMENT_WORKER_ENABLED = 'True'
`$env:ACCOUNTABILITY_ENABLED = 'True'
`$env:FRONTEND_URL = 'http://localhost:5173'
`$env:BACKEND_URL = 'http://127.0.0.1:8000'
`$env:VNPAY_RETURN_URL = 'http://localhost:5173/payment/vnpay/return'
& '.\venv\Scripts\python.exe' -m uvicorn main:app --host 127.0.0.1 --port 8000
"@ | Set-Content -Path $beLauncher -Encoding UTF8
Start-Process powershell -WindowStyle Hidden -WorkingDirectory $BackendDir -ArgumentList "-NoProfile","-ExecutionPolicy","Bypass","-File","`"$beLauncher`"" -RedirectStandardOutput (Join-Path $LogDir "backend.out.log") -RedirectStandardError (Join-Path $LogDir "backend.err.log")

if (-not $SkipFrontend) {
    Write-Host "[3/4] Checking Official Frontend (localhost:5173)..."
    $feRunning = Get-NetTCPConnection -LocalPort 5173 -State Listen -ErrorAction SilentlyContinue
    if (-not $feRunning) {
        $feLauncher = Join-Path $LogDir "_launch_frontend.ps1"
        "Set-Location '$FrontendDir'; npm run dev -- --host 127.0.0.1 --port 5173" | Set-Content -Path $feLauncher -Encoding UTF8
        Start-Process powershell -WindowStyle Hidden -WorkingDirectory $FrontendDir -ArgumentList "-NoProfile","-ExecutionPolicy","Bypass","-File","`"$feLauncher`"" -RedirectStandardOutput (Join-Path $LogDir "frontend.out.log") -RedirectStandardError (Join-Path $LogDir "frontend.err.log")
    } else {
        Write-Host "      Frontend already listening on port 5173."
    }
}

if (-not $SkipWorker) {
    Write-Host "[4/4] Checking Single-Instance Assignment Worker (prod-assignment-worker-01)..."
    $existingWorker = Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" -ErrorAction SilentlyContinue |
        Where-Object { $_.CommandLine -like '*run_assignment_worker.py*' -and $_.CommandLine -like '*--allow-production-database*' }
    if (-not $existingWorker) {
        $workerScript = Join-Path $BackendDir "scripts\prod_assignment_worker_start.ps1"
        Start-Process powershell -WindowStyle Hidden -WorkingDirectory $BackendDir -ArgumentList "-NoProfile","-ExecutionPolicy","Bypass","-File","`"$workerScript`"","-WorkerId","prod-assignment-worker-01","-PollInterval","5","-LeaseSeconds","60" -RedirectStandardOutput (Join-Path $LogDir "worker.out.log") -RedirectStandardError (Join-Path $LogDir "worker.err.log")
    } else {
        Write-Host "      Assignment Worker already running (PID $($existingWorker[0].ProcessId)) - skipping duplicate launch."
    }
}
Write-Host "Startup commands dispatched. Run scripts\status_edusuggest_official.ps1 in ~5 seconds to verify."
