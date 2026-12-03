param(
    [int]$Port = 8003,
    [string]$StagingDb = "EduSuggest_phase4_test"
)

$ErrorActionPreference = "Stop"
$BackendDir = Split-Path -Parent $PSScriptRoot
$BaseEnvFile = Join-Path $BackendDir ".env"
$StagingEnvFile = Join-Path $BackendDir ".env.vnpay-staging"

if ($StagingDb -eq "EduSuggest") {
    Write-Error "BLOCKED: Không được phép chạy VNPay Sandbox Staging trên Production database 'EduSuggest'."
    exit 3
}

if (-not (Test-Path $StagingEnvFile)) {
    Write-Error "Không tìm thấy $StagingEnvFile. Hãy sao chép từ .env.vnpay-staging.example và điền VNPAY_TMN_CODE, VNPAY_HASH_SECRET."
    exit 2
}

# Lấy DATABASE_URL nền từ .env nhưng ép chuyển sang Staging DB cô lập
$dbLine = Get-Content $BaseEnvFile | Where-Object { $_ -match '^DATABASE_URL=' } | Select-Object -First 1
if (-not $dbLine) {
    Write-Error "Không đọc được DATABASE_URL nền từ backend/.env"
    exit 2
}
$baseUrl = ($dbLine -replace '^DATABASE_URL=', '').Trim()
$env:DATABASE_URL = ($baseUrl -replace '/EduSuggest$', "/$StagingDb")

# Nạp biến từ .env.vnpay-staging (không in giá trị secret ra console)
Get-Content $StagingEnvFile | ForEach-Object {
    $line = $_.Trim()
    if (-not $line -or $line.StartsWith('#')) { return }
    $idx = $line.IndexOf('=')
    if ($idx -lt 1) { return }
    $k = $line.Substring(0, $idx).Trim()
    $v = $line.Substring($idx + 1).Trim()
    [System.Environment]::SetEnvironmentVariable($k, $v, 'Process')
}

# Bảo vệ chống chạy thiếu credentials hoặc dùng placeholder
if ([string]::IsNullOrWhiteSpace($env:VNPAY_TMN_CODE) -or $env:VNPAY_TMN_CODE -like 'REPLACE_*') {
    Write-Error "MISSING_CONFIG: Vui lòng điền VNPAY_TMN_CODE thật vào backend/.env.vnpay-staging trước khi khởi chạy."
    exit 4
}
if ([string]::IsNullOrWhiteSpace($env:VNPAY_HASH_SECRET) -or $env:VNPAY_HASH_SECRET -like 'REPLACE_*') {
    Write-Error "MISSING_CONFIG: Vui lòng điền VNPAY_HASH_SECRET thật vào backend/.env.vnpay-staging trước khi khởi chạy."
    exit 4
}
if ($env:APP_ENV -eq 'production') {
    Write-Error "BLOCKED: VNPay Sandbox chỉ được phép chạy khi APP_ENV != production."
    exit 3
}

Write-Host "[VNPay Staging] Database    : $StagingDb (Production EduSuggest được bảo vệ)"
Write-Host "[VNPay Staging] API Endpoint: http://127.0.0.1:$Port"
Write-Host "[VNPay Staging] TMN Code    : $($env:VNPAY_TMN_CODE) (HashSecret configured: length=$($env:VNPAY_HASH_SECRET.Length))"
Write-Host "[VNPay Staging] Return URL  : $($env:VNPAY_RETURN_URL)"
if ([string]::IsNullOrWhiteSpace($env:VNPAY_IPN_URL)) {
    Write-Host "[VNPay Staging] IPN URL     : (Chưa cấu hình Public HTTPS - có thể test Payment URL & Return URL; để test Live IPN hãy bật HTTPS tunnel)" -ForegroundColor Yellow
} else {
    Write-Host "[VNPay Staging] IPN URL     : $($env:VNPAY_IPN_URL)"
}

Set-Location $BackendDir
& (Join-Path $BackendDir "venv\Scripts\python.exe") -m uvicorn main:app --host 127.0.0.1 --port $Port
