param([switch]$Build, [switch]$PrepareOnly)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not $env:SURGUT_DATABASE_URL) {
    if (-not (Test-Path '.local/api-password')) { throw 'Configure surgut_reader first. See backend/README.md' }
    & $python scripts/db.py start
    if ($LASTEXITCODE) { throw 'PostgreSQL startup failed' }
}
if ($Build -or -not (Test-Path '.local/web/index.html')) {
    Push-Location frontend
    $oldBase = $env:NUXT_PUBLIC_API_BASE
    try {
        $env:NUXT_PUBLIC_API_BASE = 'same-origin'
        $env:NUXT_TELEMETRY_DISABLED = '1'
        if (-not (Test-Path 'node_modules/.bin/nuxt.cmd')) {
            npm.cmd ci
            if ($LASTEXITCODE) { throw 'npm ci failed' }
        }
        npm.cmd run generate
        if ($LASTEXITCODE -or -not (Test-Path '.output/public/index.html')) { throw 'Nuxt build failed' }
        New-Item -ItemType Directory -Force ../.local/web | Out-Null
        Copy-Item -Path .output/public/* -Destination ../.local/web -Recurse -Force -Exclude snapshot.json,boundaries.json
    } finally {
        $env:NUXT_PUBLIC_API_BASE = $oldBase
        Pop-Location
    }
}
if (-not $PrepareOnly) {
    & $python -m uvicorn backend.web:app --host 127.0.0.1 --port 3000
    if ($LASTEXITCODE) { throw 'Server stopped with an error' }
}
