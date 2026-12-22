param(
    [int]$Port = 8000
)

$ErrorActionPreference = "Stop"
$BackendDir = Split-Path -Parent $PSScriptRoot
$SandboxEnvFile = Join-Path $BackendDir ".env.vnpay-staging"

if (-not (Test-Path $SandboxEnvFile)) {
    Write-Error "Không tìm thấy $SandboxEnvFile chứa thông số VNPay Sandbox."
    exit 2
}

# Chỉ nạp đúng các biến VNPAY_* từ file riêng được bảo vệ (KHÔNG bao giờ ghi đè DATABASE_URL hay .env Production!)
$allowedVnpayKeys = @(
    'VNPAY_TMN_CODE',
    'VNPAY_HASH_SECRET',
    'VNPAY_PAYMENT_URL',
    'VNPAY_API_URL',
    'VNPAY_IPN_URL',
    'VNPAY_VERSION',
    'PAYMENT_TOKEN_ENCRYPTION_KEY',
    'PAYMENT_TOKEN_ENCRYPTION_KEY_VERSION',
    'PAYMENT_TOKEN_ENCRYPTION_PREVIOUS_KEYS'
)
Get-Content $SandboxEnvFile | ForEach-Object {
    $line = $_.Trim()
    if (-not $line -or $line.StartsWith('#')) { return }
    $idx = $line.IndexOf('=')
    if ($idx -lt 1) { return }
    $k = $line.Substring(0, $idx).Trim()
    $v = $line.Substring($idx + 1).Trim()
    if ($allowedVnpayKeys -contains $k) {
        [System.Environment]::SetEnvironmentVariable($k, $v, 'Process')
    }
}

# Production runtime flags (GĐ6.5F: PAYMENT_MODE=SANDBOX có kiểm soát, Mock Payment OFF, Automatic Assignment + Accountability ON)
$env:DEBUG = 'False'
$env:APP_ENV = 'production'
$env:FRONTEND_URL = 'http://localhost:5173'
$env:BACKEND_URL = "http://127.0.0.1:$Port"
$env:VNPAY_RETURN_URL = 'http://localhost:5173/payment/vnpay/return'

$env:COMMERCE_ENROLLMENT_GATE_ENABLED = 'True'
$env:MOCK_PAYMENT_ENABLED = 'False'
$env:PAYMENT_MODE = 'SANDBOX'
$env:ALLOW_PRODUCTION_VNPAY_SANDBOX = 'True'
$env:VNPAY_SANDBOX_ENABLED = 'True'
# Localhost Sandbox thesis-demo return settlement (strictly inactive when PAYMENT_MODE != 'SANDBOX')
$env:ALLOW_SANDBOX_RETURN_SETTLEMENT = 'True'
# Set VNPAY_TOKENIZATION_ENABLED='False' to disable Tokenization independently without removing PAYMENT_TOKEN_ENCRYPTION_KEY
$env:VNPAY_TOKENIZATION_ENABLED = 'True'
# GĐ6.3E Recommendation Engine version ('v2' = optimized TF-IDF + Cosine; set 'v1' for instant legacy rollback)
$env:RECOMMENDATION_ENGINE_VERSION = 'v2'
# Log rotation (10 MB x 5 backups) with SQL query INFO echo disabled by default
$env:SYSTEM_LOG_FILE = 'logs/system.log'
$env:SYSTEM_LOG_MAX_BYTES = '10485760'
$env:SYSTEM_LOG_BACKUP_COUNT = '5'
$env:LOG_SQL_QUERIES = 'False'

# Financial workers remain OFF until separately approved
$env:FINANCIAL_INTEGRITY_WORKFLOW_ENABLED = 'True'
$env:PAYMENT_RECONCILIATION_WORKER_ENABLED = 'False'
$env:PAYMENT_AUTO_GATEWAY_QUERY_ENABLED = 'False'
$env:PAYMENT_AUTO_RESTORE_ENABLED = 'False'

# Automatic Expert Assignment & Accountability remain ON
$env:AUTO_ASSIGNMENT_WORKFLOW_ENABLED = 'True'
$env:AUTO_ASSIGNMENT_WORKER_ENABLED = 'True'
$env:ACCOUNTABILITY_ENABLED = 'True'

Write-Host "[EduSuggest Production 8000] PAYMENT_MODE=SANDBOX | TMN=$($env:VNPAY_TMN_CODE) | ReturnURL=$($env:VNPAY_RETURN_URL) | Mock=OFF | Assignment=ON"

Set-Location $BackendDir
& (Join-Path $BackendDir "venv\Scripts\python.exe") -m uvicorn main:app --host 127.0.0.1 --port $Port
