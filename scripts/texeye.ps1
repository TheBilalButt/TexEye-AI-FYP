# TexEye AI - local development launcher (Windows).
# Called by Start_TexEye_AI.bat, Stop_TexEye_AI.bat and Start_Mobile_App.bat.
#   powershell -ExecutionPolicy Bypass -File scripts\texeye.ps1 start|stop|status|mobile [-NoBrowser]
param(
    [Parameter(Mandatory)][ValidateSet('start', 'stop', 'status', 'mobile')][string]$Action,
    [switch]$NoBrowser
)
$ErrorActionPreference = 'Stop'
$Root    = Split-Path -Parent $PSScriptRoot
$Tools   = Join-Path $env:LOCALAPPDATA 'TexEyeTools'
$PgBin   = Join-Path $Tools 'pgsql\bin'
$PgData  = Join-Path $Tools 'pgdata'
$NodeDir = Join-Path $Tools 'node'
$Logs    = Join-Path $Root 'logs'
$RunDir  = Join-Path $Logs 'run'
$Py      = Join-Path $Root 'backend\.venv\Scripts\python.exe'
$ApiUrl  = 'http://127.0.0.1:8000/api/health'
$WebUrl  = 'http://localhost:5173'

New-Item -ItemType Directory -Force $Logs, $RunDir | Out-Null
$env:Path = "$NodeDir;$PgBin;$env:Path"
if (Test-Path (Join-Path $Tools 'jdk')) { $env:JAVA_HOME = (Get-ChildItem (Join-Path $Tools 'jdk') -Directory | Select-Object -First 1).FullName; $env:Path = "$env:JAVA_HOME\bin;$env:Path" }
if (Test-Path (Join-Path $Tools 'android-sdk')) { $env:ANDROID_HOME = Join-Path $Tools 'android-sdk'; $env:Path = "$env:ANDROID_HOME\platform-tools;$env:Path" }

function Say($msg, $color = 'Gray') { Write-Host $msg -ForegroundColor $color }
function Fail($msg) { Say ''; Say "ERROR: $msg" Red; Say "Logs are in $Logs" Yellow; exit 1 }

function Test-Port([int]$port) {
    [bool](Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)
}
function Wait-Url([string]$url, [int]$seconds) {
    $deadline = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $deadline) {
        try { $r = Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 3; if ($r.StatusCode -eq 200) { return $true } } catch {}
        Start-Sleep -Milliseconds 700
    }
    return $false
}
function Start-Hidden([string]$name, [string]$exe, [string[]]$argv, [string]$cwd) {
    $p = Start-Process -FilePath $exe -ArgumentList $argv -WorkingDirectory $cwd -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $Logs "$name.log") -RedirectStandardError (Join-Path $Logs "$name.err.log")
    Set-Content (Join-Path $RunDir "$name.pid") $p.Id
    return $p
}
function Stop-Tree([int]$procId) {
    # stop the process and everything it started (npm -> node -> vite, uvicorn workers)
    Get-CimInstance Win32_Process -Filter "ParentProcessId=$procId" -ErrorAction SilentlyContinue | ForEach-Object { Stop-Tree $_.ProcessId }
    Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
}
function Stop-Named([string]$name) {
    $f = Join-Path $RunDir "$name.pid"
    if (Test-Path $f) { $procId = [int](Get-Content $f); Stop-Tree $procId; Remove-Item $f -Force; Say "  stopped $name" }
}

function Start-Database {
    if (-not (Test-Path (Join-Path $PgBin 'pg_ctl.exe'))) { Fail "PostgreSQL is not installed at $PgBin." }
    if (-not (Test-Path $PgData)) { Fail "The database folder $PgData is missing." }
    & (Join-Path $PgBin 'pg_isready.exe') -h localhost -p 5432 -q
    if ($LASTEXITCODE -eq 0) { Say '  database already running' Green; return }
    # Launched as its own hidden process: the server inherits pg_ctl's handles, so piping pg_ctl
    # here would keep this script waiting for as long as PostgreSQL runs.
    Start-Process -FilePath (Join-Path $PgBin 'pg_ctl.exe') -WindowStyle Hidden `
        -ArgumentList @('-D', "`"$PgData`"", '-l', "`"$(Join-Path $Logs 'postgresql.log')`"", 'start') | Out-Null
    $deadline = (Get-Date).AddSeconds(60)
    do { Start-Sleep -Milliseconds 700; & (Join-Path $PgBin 'pg_isready.exe') -h localhost -p 5432 -q } while ($LASTEXITCODE -ne 0 -and (Get-Date) -lt $deadline)
    if ($LASTEXITCODE -ne 0) { Fail 'PostgreSQL did not start. See logs\postgresql.log.' }
    Say '  database started (PostgreSQL 16 on localhost:5432)' Green
}

function Start-Backend {
    if (-not (Test-Path $Py)) { Fail 'The back-end Python environment (backend\.venv) is missing.' }
    if (-not (Test-Path (Join-Path $Root 'backend\.env'))) { Fail 'backend\.env is missing.' }
    if (Test-Port 8000) {
        if (Wait-Url $ApiUrl 3) { Say '  back-end already running' Green; return }
        Fail 'Port 8000 is used by another program. Close it and try again.'
    }
    Push-Location (Join-Path $Root 'backend')
    try {
        $ErrorActionPreference = 'Continue'   # alembic logs to stderr; judge success by exit code
        & $Py -m alembic upgrade head 2>&1 | ForEach-Object { "$_" } | Out-File (Join-Path $Logs 'migrations.log') -Encoding utf8
        $ErrorActionPreference = 'Stop'
        if ($LASTEXITCODE -ne 0) { Fail 'Database migrations failed. See logs\migrations.log.' }
    } finally { Pop-Location }
    # 0.0.0.0 so the Floor Operator phone on the same Wi-Fi can reach the API.
    Start-Hidden 'backend' $Py @('-m', 'uvicorn', 'app.main:app', '--host', '0.0.0.0', '--port', '8000') (Join-Path $Root 'backend') | Out-Null
    if (-not (Wait-Url $ApiUrl 45)) { Fail 'The back-end did not become ready. See logs\backend.err.log.' }
    Say '  back-end ready  (http://localhost:8000/docs)' Green
}

function Start-Web {
    if (-not (Test-Path (Join-Path $Root 'node_modules'))) { Fail 'node_modules is missing. Run npm install in the project folder.' }
    if (Test-Port 5173) {
        if (Wait-Url $WebUrl 3) { Say '  web app already running' Green; return }
        Fail 'Port 5173 is used by another program. Close it and try again.'
    }
    Start-Hidden 'web' (Join-Path $NodeDir 'node.exe') @((Join-Path $Root 'node_modules\vite\bin\vite.js'), '--port', '5173', '--strictPort') (Join-Path $Root 'web') | Out-Null
    if (-not (Wait-Url $WebUrl 45)) { Fail 'The web app did not become ready. See logs\web.err.log.' }
    Say "  web app ready   ($WebUrl)" Green
}

function Get-LanIp {
    $ip = Get-NetIPConfiguration -ErrorAction SilentlyContinue | Where-Object { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up' } |
        Select-Object -First 1 -ExpandProperty IPv4Address | Select-Object -First 1 -ExpandProperty IPAddress
    if ($ip) { $ip } else { '127.0.0.1' }
}

switch ($Action) {
    'start' {
        Say 'Starting TexEye AI...' Cyan
        Start-Database; Start-Backend; Start-Web
        $ip = Get-LanIp
        Say ''
        Say 'TexEye AI is running.' Cyan
        Say "  Web app:            $WebUrl"
        Say '  API documentation:  http://localhost:8000/docs'
        Say "  Phone server URL:   http://${ip}:8000   (enter under 'Server' on the app's sign-in screen)"
        Say '  Development accounts: see DEV_ACCOUNTS.local.txt'
        Say '  To stop everything, run Stop_TexEye_AI.bat'
        if (-not $NoBrowser) { Start-Process $WebUrl }
    }
    'stop' {
        Say 'Stopping TexEye AI...' Cyan
        Stop-Named 'web'; Stop-Named 'backend'; Stop-Named 'metro'
        & (Join-Path $PgBin 'pg_isready.exe') -h localhost -p 5432 -q
        if ($LASTEXITCODE -eq 0) { & (Join-Path $PgBin 'pg_ctl.exe') -D $PgData -m fast -w stop | Out-Null; Say '  stopped database' }
        Say 'TexEye AI stopped. Your data is kept in the database.' Green
    }
    'status' {
        & (Join-Path $PgBin 'pg_isready.exe') -h localhost -p 5432
        Say ("back-end: " + $(if (Wait-Url $ApiUrl 2) { 'running' } else { 'stopped' }))
        Say ("web app:  " + $(if (Wait-Url $WebUrl 2) { 'running' } else { 'stopped' }))
    }
    'mobile' {
        Say 'Preparing the Floor Operator app...' Cyan
        Start-Database; Start-Backend
        $ip = Get-LanIp
        Say "  The phone must be on the same Wi-Fi. Server address for the app: http://${ip}:8000" Yellow
        $apk = Join-Path $Root 'build\TexEye_AI_FloorOperator.apk'
        $adb = if ($env:ANDROID_HOME) { Join-Path $env:ANDROID_HOME 'platform-tools\adb.exe' } else { $null }
        if ((Test-Path $apk) -and $adb -and (Test-Path $adb)) {
            $devices = & $adb devices | Select-Object -Skip 1 | Where-Object { $_ -match '\tdevice$' }
            if ($devices) {
                Say '  Android phone found over USB - installing the APK...'
                & $adb install -r $apk
                if ($LASTEXITCODE -eq 0) { Say '  Installed. Open "TexEye AI" on the phone.' Green } else { Say '  Install failed; see the message above.' Red }
            } else {
                Say "  No phone connected over USB with USB debugging on." Yellow
                Say "  Copy this file to the phone and open it to install: $apk" Yellow
            }
        } elseif (Test-Path $apk) {
            Say "  Install this APK on the phone: $apk" Yellow
        } else {
            Say '  No APK has been built yet. See README.md, section "Android app".' Yellow
        }
        Say ''
        Say 'Back-end is running for the phone. Run Stop_TexEye_AI.bat when finished.' Green
    }
}
