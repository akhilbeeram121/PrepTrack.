# Windows development mode: Django API on 127.0.0.1:8000 + Vite hot reload on http://127.0.0.1:5173.
#   .\dev.cmd   (run .\start.cmd once first so the Python environment exists)
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Py = Join-Path $Backend ".venv\Scripts\python.exe"
if (-not (Test-Path $Py)) { throw "Run .\start.cmd once first to set up the Python environment." }

# Reuse start.ps1's time zone detection without starting the server.
if (-not $env:PREPTRACK_TIMEZONE) {
    $out = $null
    try { if ([System.TimeZoneInfo]::TryConvertWindowsIdToIanaId((Get-TimeZone).Id, [ref]$out)) { $env:PREPTRACK_TIMEZONE = $out } } catch { }
    if (-not $env:PREPTRACK_TIMEZONE -and (Get-TimeZone).Id -eq "India Standard Time") { $env:PREPTRACK_TIMEZONE = "Asia/Kolkata" }
}

Push-Location $Backend
& $Py manage.py migrate --noinput | Out-Null
& $Py manage.py seed_demo --if-empty
& $Py manage.py import_question_dataset --if-older-than 30
if ($LASTEXITCODE -ne 0) { Write-Host "Couldn't download the company-tagged questions (offline?). Curated questions still work." }
$env:PREPTRACK_DEBUG = "1"
$api = Start-Process -FilePath $Py -ArgumentList "manage.py", "runserver", "127.0.0.1:8000" -NoNewWindow -PassThru
Pop-Location

try {
    Push-Location (Join-Path $Root "frontend")
    if (-not (Test-Path "node_modules")) { npm.cmd install --no-audit --no-fund }
    Write-Host "Open http://127.0.0.1:5173"
    npm.cmd run dev
} finally {
    Pop-Location
    if ($api -and -not $api.HasExited) { Stop-Process -Id $api.Id -Force }
}
