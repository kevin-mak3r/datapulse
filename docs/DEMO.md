# Demo local de DataPulse

[Abrir la demo para entrevistas](http://localhost:3069/)

La empresa ficticia Andes Retail tiene 3.806 ventas entre enero de 2025 y noviembre de 2026. La demo usa una API, una cola y una base separadas de la instancia de desarrollo. Puedes importar muestras, generar archivos y cambiar filtros durante la presentación.

## Recorrido de tres minutos

1. En **Resumen**, compara ingresos, volumen y ticket medio. Selecciona una sucursal y abre **Ver valores mensuales** para mostrar cómo se puede filtrar el gráfico con teclado.
2. En **Importaciones**, carga [errores.xlsx](../database/samples/errores.xlsx). Valida el mapeo, abre **Errores** y muestra el CSV de incidencias. Cancela la muestra si quieres conservar los totales originales.
3. En **Reportes**, agrupa por sucursal y descarga un XLSX. En **Pronósticos**, calcula la media móvil usando el histórico completo y explica el error medio que devuelve la aplicación.

Para arrancar o recuperar la clave, abre PowerShell 7 en la raíz y ejecuta:

```powershell
./scripts/recruiter-demo.ps1 -CopiarClave
```

Entra como `demo@datapulse.pe` y pega la contraseña generada. El parámetro `-CopiarClave` coloca esa contraseña en el portapapeles. El archivo de entorno vive en `%LOCALAPPDATA%/DataPulse-Demo/demo.env`.

## Carga sostenida reproducible

```powershell
python scripts/load_dashboard.py --env-file "$env:LOCALAPPDATA/DataPulse-Demo/demo.env" --seconds 180 --workers 6
```

El script usa seis clientes autenticados, envía una lectura por cliente cada segundo y compara los indicadores antes y después. Incluye resumen con y sin filtro, ventas, importaciones y reportes. Las cifras son mediciones de laboratorio en loopback.

## Detener la demo

```powershell
docker compose --project-name datapulse-demo --env-file "$env:LOCALAPPDATA/DataPulse-Demo/demo.env" stop
```
