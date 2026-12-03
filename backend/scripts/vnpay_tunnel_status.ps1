$ErrorActionPreference = "SilentlyContinue"
Write-Host "=== EduSuggest VNPay Staging Tunnel & Strict Proxy Status ==="
$cf = Get-Process -Name "cloudflared" -ErrorAction SilentlyContinue
if ($cf) {
    $cf | ForEach-Object { Write-Host "[RUNNING] cloudflared PID=$($_.Id)" -ForegroundColor Green }
} else {
    Write-Host "[STOPPED] cloudflared" -ForegroundColor Yellow
}

$proxy = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*vnpay_staging_public_proxy.py*' }
if ($proxy) {
    $proxy | ForEach-Object { Write-Host "[RUNNING] vnpay_staging_public_proxy.py PID=$($_.ProcessId)" -ForegroundColor Green }
} else {
    Write-Host "[STOPPED] vnpay_staging_public_proxy.py" -ForegroundColor Yellow
}

$prodWorker = Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*prod-assignment-worker-01*' }
if ($prodWorker) {
    $prodWorker | ForEach-Object { Write-Host "[HEALTHY] Production Assignment Worker PID=$($_.ProcessId)" -ForegroundColor Cyan }
}
