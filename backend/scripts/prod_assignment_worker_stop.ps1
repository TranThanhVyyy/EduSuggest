# EduSuggest Production Assignment Worker - Graceful Stop Script (ASCII-safe $PSScriptRoot)
param([int]$WaitSeconds = 15)
$BackendDir = Split-Path -Parent $PSScriptRoot
$ControlDir = Join-Path $BackendDir "logs\prod-assignment-worker"
if (-not (Test-Path $ControlDir)) {
    Write-Host "No control directory found at $ControlDir."
    exit 0
}
$pidFiles = Get-ChildItem $ControlDir -Filter "worker-*.pid"
foreach ($pf in $pidFiles) {
    $meta = Get-Content $pf.FullName -Raw | ConvertFrom-Json
    if ($meta.database -ne "EduSuggest") {
        Write-Warning "Skipping PID $($meta.pid) targeting non-production DB '$($meta.database)'."
        continue
    }
    $stopFile = Join-Path $ControlDir "worker-$($meta.pid).stop"
    Set-Content -Path $stopFile -Value "stop" -Encoding Ascii
    Write-Host "Graceful stop signal written for PID $($meta.pid) ($($meta.worker_id)) targeting $($meta.database)."
}
Start-Sleep -Seconds $WaitSeconds
& (Join-Path $PSScriptRoot "prod_assignment_worker_status.ps1")
