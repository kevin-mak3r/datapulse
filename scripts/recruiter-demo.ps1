param([switch]$CopiarClave)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$private = Join-Path $env:LOCALAPPDATA 'DataPulse-Demo'
New-Item -ItemType Directory -Force $private | Out-Null
$envFile = Join-Path $private 'demo.env'

if (!(Test-Path -LiteralPath $envFile)) {
    $settings = foreach ($name in 'DB_PASSWORD', 'REDIS_PASSWORD', 'DEMO_PASSWORD') {
        "$name=$([Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(20)))"
    }
    $settings += @(
        'WEB_ORIGIN=http://localhost:3069'
        'NEXT_PUBLIC_API_URL=http://localhost:8069/api'
        'DP_WEB_PORT=3069'
        'DP_API_PORT=8069'
        'DP_PG_PORT=55439'
        'DP_REDIS_PORT=6389'
    )
    Set-Content -LiteralPath $envFile -Value $settings
}
$compose = @('--project-directory', $root, '--env-file', $envFile, '--project-name', 'datapulse-demo', '-f', (Join-Path $root 'compose.yaml'))
# Verify the resolved topology before the demo can start or seed a database.
$json = docker compose @compose config --format json
if ($LASTEXITCODE) { throw 'No se pudo validar la configuración de la demo' }
$config = $json | ConvertFrom-Json
Remove-Variable json
$ports = @{ web = 3069; api = 8069; db = 55439; redis = 6389 }
foreach ($service in $ports.Keys) {
    $binding = @($config.services.$service.ports)
    if ($binding.Count -ne 1 -or $binding[0].host_ip -ne '127.0.0.1' -or $binding[0].published -ne $ports[$service]) {
        throw "Puerto inesperado en la demo ($service)"
    }
}
if ($config.volumes.pg.name -ne 'datapulse-demo_pg_alpine' -or
    $config.volumes.queue.name -ne 'datapulse-demo_queue' -or
    $config.services.api.environment.WEB_ORIGIN -ne 'http://localhost:3069' -or
    $config.services.web.build.args.NEXT_PUBLIC_API_URL -ne 'http://localhost:8069/api') {
    throw 'Configuración incompatible con el aislamiento de la demo'
}
Remove-Variable config
docker compose @compose up -d --build --wait --wait-timeout 140
if ($LASTEXITCODE) { throw 'No se pudo iniciar la demo de DataPulse' }
docker compose @compose exec -T api python seed.py
if ($LASTEXITCODE) { throw 'No se pudieron preparar los datos ficticios' }
if ($CopiarClave) {
    $line = Get-Content -LiteralPath $envFile | Where-Object { $_ -like 'DEMO_PASSWORD=*' }
    Set-Clipboard -Value ($line -split '=', 2)[1]
    Write-Host 'Contraseña de la demo copiada al portapapeles.'
}
Write-Host 'Demo local en http://localhost:3069. Usuario demo@datapulse.pe.'
