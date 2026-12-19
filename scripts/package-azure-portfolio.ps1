param(
    [Parameter(Mandatory)]
    [string] $Destination
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path $PSScriptRoot -Parent
$destinationPath = [IO.Path]::GetFullPath($Destination)
if (Test-Path -LiteralPath $destinationPath) {
    throw 'El destino debe ser una carpeta nueva.'
}

New-Item -ItemType Directory -Path $destinationPath | Out-Null
$archive = Join-Path $destinationPath 'backend.zip'
$api = Join-Path $destinationPath 'api'
$site = Join-Path $destinationPath 'site'
$overlay = Join-Path $repo 'infrastructure/azure/portfolio'

git -C $repo archive --format=zip --output=$archive HEAD:backend
if ($LASTEXITCODE) { throw 'No se pudo empaquetar backend desde Git.' }
Expand-Archive -LiteralPath $archive -DestinationPath $api
New-Item -ItemType Directory -Path $site | Out-Null
Copy-Item -Path "$api/portfolio/*", "$overlay/site/*" -Destination $site
Copy-Item -Path "$overlay/api/*" -Destination $api -Recurse -Force
Remove-Item -LiteralPath $archive
