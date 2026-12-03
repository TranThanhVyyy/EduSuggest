# EduSuggest Production Assignment Worker - Start Script (No plaintext secrets, ASCII-safe $PSScriptRoot)
param(
    [string]$WorkerId = "prod-assignment-worker-01",
    [double]$PollInterval = 5.0,
    [int]$LeaseSeconds = 60,
    [switch]$DisableAccountability
)
$ErrorActionPreference = "Stop"
$BackendDir = Split-Path -Parent $PSScriptRoot
$ControlDir = Join-Path $BackendDir "logs\prod-assignment-worker"
$LogFile = Join-Path $ControlDir "$WorkerId.jsonl"
New-Item -ItemType Directory -Force -Path $ControlDir | Out-Null

$env:DEBUG = "False"
$env:APP_ENV = "production"
$env:AUTO_ASSIGNMENT_WORKFLOW_ENABLED = "True"
$env:AUTO_ASSIGNMENT_WORKER_ENABLED = "True"
$env:ACCOUNTABILITY_ENABLED = if ($DisableAccountability) { "False" } else { "True" }

Set-Location $BackendDir
& ".\venv\Scripts\python.exe" "scripts\run_assignment_worker.py" `
    --allow-production-database `
    --expected-database EduSuggest `
    --worker-id $WorkerId `
    --poll-interval $PollInterval `
    --lease-seconds $LeaseSeconds `
    --log-file $LogFile `
    --control-dir $ControlDir
