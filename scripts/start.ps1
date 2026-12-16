$ErrorActionPreference='Stop'
Set-Location (Split-Path $PSScriptRoot)
if(!(Test-Path .env)){
  'DB_PASSWORD','REDIS_PASSWORD','DEMO_PASSWORD' | ForEach-Object {
    "$_="+[Convert]::ToHexString([Security.Cryptography.RandomNumberGenerator]::GetBytes(20))
  } | Set-Content .env
}
docker compose up --build -d --wait
if($LASTEXITCODE){throw 'Revisa docker compose logs'}
docker compose exec -T api python seed.py
if($LASTEXITCODE){throw 'Fallo al cargar la demo'}
Write-Host 'http://localhost:3066 · demo@datapulse.pe · contraseña en .env (DEMO_PASSWORD)'
