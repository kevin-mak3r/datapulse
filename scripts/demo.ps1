$line = Get-Content (Join-Path $PSScriptRoot '../.env') | Where-Object { $_ -like 'DEMO_PASSWORD=*' }
if(!$line){throw 'Falta DEMO_PASSWORD'}
Set-Clipboard -Value ($line -split '=',2)[1]
Write-Host 'Contraseña copiada para demo@datapulse.pe. Reemplaza el portapapeles después de ingresar.'
