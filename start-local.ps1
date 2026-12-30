param([switch]$Demo)
$ErrorActionPreference = 'Stop'
$server = $null
$oldUrl = $env:DATABASE_URL
$oldMode = $env:APP_ENV
$oldDemo = $env:BRANCH_SQLITE_DEMO
$oldPilot = $env:PILOT_CODE
$oldTarget = $env:API_TARGET
$venvPython = Join-Path $PSScriptRoot 'backend\.venv\Scripts\python.exe'
$python = if (Test-Path $venvPython) { $venvPython } else { (Get-Command python).Source }
Push-Location "$PSScriptRoot/backend"
try {
    $env:APP_ENV = 'local'
    $env:BRANCH_SQLITE_DEMO = '0'
    if ($Demo) {
        $demoFile = if ($env:BRANCH_DEMO_FILE) { $env:BRANCH_DEMO_FILE } else { 'branch.db' }
        $env:BRANCH_SQLITE_DEMO = '1'
        $env:DATABASE_URL = "sqlite:///$demoFile"
        $env:PILOT_CODE = ''
    }
    & $python -m alembic upgrade head
    if ($LASTEXITCODE) { throw 'Local migration failed' }
    if ($Demo) {
        & $python -m app.seed
        if ($LASTEXITCODE) { throw 'Local sample setup failed' }
    }
    $server = Start-Process -FilePath $python -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -PassThru -WindowStyle Hidden
    $ready = $false
    for ($attempt = 0; $attempt -lt 80; $attempt++) {
        if ($server.HasExited) { throw 'Could not start the API on port 8000' }
        try {
            $res = Invoke-WebRequest -Uri 'http://127.0.0.1:8000/api/session' -UseBasicParsing -TimeoutSec 1
            if ($res.StatusCode -eq 200) { $ready = $true; break }
        } catch {}
        Start-Sleep -Milliseconds 250
    }
    if (-not $ready) { throw 'FastAPI did not start on port 8000.' }
    Set-Location "$PSScriptRoot/frontend"
    $env:API_TARGET = 'http://127.0.0.1:8000'
    npm.cmd run dev -- --strictPort
} finally {
    if ($server -and !$server.HasExited) { Stop-Process -InputObject $server }
    $env:DATABASE_URL = $oldUrl
    $env:APP_ENV = $oldMode
    $env:BRANCH_SQLITE_DEMO = $oldDemo
    $env:PILOT_CODE = $oldPilot
    $env:API_TARGET = $oldTarget
    Pop-Location
}
