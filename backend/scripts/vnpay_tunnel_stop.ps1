$ErrorActionPreference = "SilentlyContinue"
Write-Host "=== Stopping EduSuggest VNPay Staging Tunnel & Strict Proxy (Production untouched) ==="
Get-Process -Name "cloudflared" -ErrorAction SilentlyContinue | ForEach-Object {
    Stop-Process -Id $_.Id -Force
    Write-Host "[STOPPED] cloudflared PID=$($_.Id)" -ForegroundColor Yellow
}
Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*vnpay_staging_public_proxy.py*' } | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force
    Write-Host "[STOPPED] vnpay_staging_public_proxy.py PID=$($_.ProcessId)" -ForegroundColor Yellow
}
Write-Host "Hoàn tất dừng tunnel. Production 5173/8000 và Production Assignment Worker không bị ảnh hưởng." -ForegroundColor Green
