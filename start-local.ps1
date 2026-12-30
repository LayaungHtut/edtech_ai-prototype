param([switch]$Demo)
$ErrorActionPreference = 'Stop'
$server = $null
$oldUrl = $env:DATABASE_URL
$oldMode = $env:APP_ENV
$oldDemo = $env:BRANCH_SQLITE_DEMO
$oldTarget = $env:API_TARGET
Push-Location "$PSScriptRoot/backend"
try {
    $env:APP_ENV = 'local'
    $env:BRANCH_SQLITE_DEMO = '0'
    if ($Demo) {
        $env:BRANCH_SQLITE_DEMO = '1'
        $env:DATABASE_URL = 'sqlite:///branch.db'
    }
    python -m alembic upgrade head
    if ($LASTEXITCODE) { throw 'Local migration failed' }
    if ($Demo) {
        python -m app.seed
        if ($LASTEXITCODE) { throw 'Local sample setup failed' }
    }
    $server = Start-Process -FilePath (Get-Command python).Source -ArgumentList '-m','uvicorn','app.main:app','--port','8000' -PassThru -WindowStyle Hidden
    Start-Sleep -Seconds 3
    if ($server.HasExited) { throw 'Could not start the API on port 8000' }
    Set-Location "$PSScriptRoot/frontend"
    $env:API_TARGET = 'http://127.0.0.1:8000'
    npm.cmd run dev -- --strictPort
} finally {
    if ($server -and !$server.HasExited) { Stop-Process -InputObject $server }
    $env:DATABASE_URL = $oldUrl
    $env:APP_ENV = $oldMode
    $env:BRANCH_SQLITE_DEMO = $oldDemo
    $env:API_TARGET = $oldTarget
    Pop-Location
}
