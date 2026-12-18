$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
if(!(Test-Path .env)){
  'DB_PASSWORD','REDIS_PASSWORD','DEMO_PASSWORD' | ForEach-Object {
    "$_="+[Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(20))
  } | Set-Content .env
}
docker volume inspect datapulse06_pg *> $null
$hasDebianVolume = $LASTEXITCODE -eq 0
docker volume inspect datapulse06_pg_alpine *> $null
if ($hasDebianVolume -and $LASTEXITCODE -ne 0) {
  throw 'Existe un volumen Debian anterior. Restaura su respaldo en el volumen Alpine antes de iniciar. Consulta docs/POSTGRESQL_GUIDE.md.'
}
docker compose up --build -d --wait
if($LASTEXITCODE){throw 'Revisa docker compose logs'}
docker compose exec -T api python seed.py
if($LASTEXITCODE){throw 'Fallo al cargar la demo'}
Write-Host 'http://localhost:3066 · demo@datapulse.pe · contraseña en .env (DEMO_PASSWORD)'
