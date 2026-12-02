# PrepTrack for Windows: one-command local start (free, loopback only). Same steps as start.sh.
#   .\start.cmd                 (or: powershell -ExecutionPolicy Bypass -File .\start.ps1)
#   $env:PORT=8080; .\start.cmd use a different port
$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
# Sign-in (Supabase) and database settings, if this computer has a private .env.
$EnvFile = Join-Path $Root ".env"
if (Test-Path $EnvFile) {
    foreach ($line in Get-Content $EnvFile) {
        if ($line -match "^([A-Z_][A-Z0-9_]*)='(.*)'$") { Set-Item -Path "env:$($Matches[1])" -Value $Matches[2] }
    }
}
$MigrateUrl = if ($env:MIGRATE_DATABASE_URL) { $env:MIGRATE_DATABASE_URL } else { $env:DATABASE_URL }
$Port = if ($env:PORT) { $env:PORT } else { "8000" }
$HostAddr = "127.0.0.1"   # never exposed to your network
$Py = Join-Path $Backend ".venv\Scripts\python.exe"

function Say($text) { Write-Host "> $text" -ForegroundColor Yellow }
function Run($exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed: $exe $($arguments -join ' ')" }
}

# Windows has no /etc/localtime, so tell PrepTrack your IANA time zone (otherwise it uses UTC).
function Set-PrepTrackTimeZone {
    if ($env:PREPTRACK_TIMEZONE) { return }
    $windowsId = (Get-TimeZone).Id
    $iana = $null
    try {
        $out = $null
        if ([System.TimeZoneInfo]::TryConvertWindowsIdToIanaId($windowsId, [ref]$out)) { $iana = $out }
    } catch { }   # Windows PowerShell 5.1 (.NET Framework) lacks this API
    if (-not $iana) {
        $map = @{
            "India Standard Time" = "Asia/Kolkata"; "Sri Lanka Standard Time" = "Asia/Colombo"
            "Nepal Standard Time" = "Asia/Kathmandu"; "Bangladesh Standard Time" = "Asia/Dhaka"
            "Arabian Standard Time" = "Asia/Dubai"; "Singapore Standard Time" = "Asia/Singapore"
            "China Standard Time" = "Asia/Shanghai"; "Tokyo Standard Time" = "Asia/Tokyo"
            "GMT Standard Time" = "Europe/London"; "W. Europe Standard Time" = "Europe/Berlin"
            "Central Europe Standard Time" = "Europe/Budapest"; "Romance Standard Time" = "Europe/Paris"
            "Eastern Standard Time" = "America/New_York"; "Central Standard Time" = "America/Chicago"
            "Mountain Standard Time" = "America/Denver"; "Pacific Standard Time" = "America/Los_Angeles"
            "AUS Eastern Standard Time" = "Australia/Sydney"; "UTC" = "UTC"
        }
        $iana = $map[$windowsId]
    }
    if ($iana) { $env:PREPTRACK_TIMEZONE = $iana }
    else { Write-Host "Couldn't map time zone '$windowsId'. Set PREPTRACK_TIMEZONE (e.g. Asia/Kolkata) to fix 'today'." -ForegroundColor Red }
}

$python = Get-Command py -ErrorAction SilentlyContinue
$pythonArgs = @("-3")
if (-not $python) { $python = Get-Command python -ErrorAction SilentlyContinue; $pythonArgs = @() }
if (-not $python) { throw "Python 3.10+ is required (https://www.python.org/downloads/). Tick 'Add python.exe to PATH' while installing." }
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "Node.js 20+ is required (https://nodejs.org/)." }

# 1. Python environment
if (-not (Test-Path $Py)) {
    Say "Creating Python virtual environment"
    Run $python.Source ($pythonArgs + @("-m", "venv", (Join-Path $Backend ".venv")))
}
$reqHash = (Get-FileHash (Join-Path $Backend "requirements.txt") -Algorithm SHA1).Hash
$hashFile = Join-Path $Backend ".venv\.req-hash"
if (-not (Test-Path $hashFile) -or (Get-Content $hashFile -Raw).Trim() -ne $reqHash) {
    Say "Installing Python packages"
    Run $Py @("-m", "pip", "install", "--quiet", "--upgrade", "pip")
    # tzdata gives Windows the IANA time zone database that zoneinfo needs.
    Run $Py @("-m", "pip", "install", "--quiet", "-r", (Join-Path $Backend "requirements.txt"), "tzdata")
    Set-Content -Path $hashFile -Value $reqHash
}

# 2. Frontend build (only when sources changed)
Push-Location $Frontend
try {
    if (-not (Test-Path "node_modules")) { Say "Installing frontend packages"; Run "npm.cmd" @("install", "--no-audit", "--no-fund") }
    $index = Join-Path $Frontend "dist\index.html"
    $stale = -not (Test-Path $index)
    if (-not $stale) {
        $built = (Get-Item $index).LastWriteTime
        $stale = [bool](Get-ChildItem -Path "src", "index.html" -Recurse -File | Where-Object { $_.LastWriteTime -gt $built } | Select-Object -First 1)
    }
    if ($stale) { Say "Building the web app"; Run "npm.cmd" @("run", "build", "--silent") }
} finally { Pop-Location }

# 3. Database, static files and question dataset
Set-PrepTrackTimeZone
Push-Location $Backend
try {
    Say "Preparing the database"
    $AppUrl = $env:DATABASE_URL; if ($MigrateUrl) { $env:DATABASE_URL = $MigrateUrl }
    Run $Py @("manage.py", "migrate", "--noinput") | Out-Null
    if ($AppUrl) { $env:DATABASE_URL = $AppUrl } else { Remove-Item env:DATABASE_URL -ErrorAction SilentlyContinue }
    Run $Py @("manage.py", "collectstatic", "--noinput", "--clear") | Out-Null
    & $Py manage.py import_question_dataset --if-older-than 30
    if ($LASTEXITCODE -ne 0) { Say "Couldn't download the company-tagged questions (offline?). Curated questions still work; it retries next start." }

    # 4. Serve on loopback only
    $url = "http://${HostAddr}:$Port"
    Say "PrepTrack is running at $url  (press Ctrl+C to stop)"
    Start-Job -ScriptBlock { Start-Sleep -Seconds 2; Start-Process $using:url } | Out-Null
    & (Join-Path $Backend ".venv\Scripts\waitress-serve.exe") "--listen=${HostAddr}:$Port" --threads=4 --ident=PrepTrack preptrack.wsgi:application
} finally { Pop-Location }
