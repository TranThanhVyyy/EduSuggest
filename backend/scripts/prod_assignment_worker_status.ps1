# EduSuggest Production Assignment Worker - Status Check Script (ASCII-safe $PSScriptRoot)
$BackendDir = Split-Path -Parent $PSScriptRoot
$ControlDir = Join-Path $BackendDir "logs\prod-assignment-worker"
Write-Host "=== PID Control Files ==="
if (Test-Path $ControlDir) {
    Get-ChildItem $ControlDir -Filter "worker-*.pid" | ForEach-Object {
        Write-Host "$($_.Name): $(Get-Content $_.FullName -Raw)"
    }
}
Write-Host "=== Active Production Assignment Worker OS Processes ==="
Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" |
    Where-Object { $_.CommandLine -like '*run_assignment_worker.py*' -and $_.CommandLine -like '*--allow-production-database*' } |
    Select-Object ProcessId, CreationDate, CommandLine | Format-List
