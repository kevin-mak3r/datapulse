# DataPulse

DataPulse convierte archivos CSV y XLSX en un dashboard de ventas, reportes descargables y pronósticos. La demo local de **Andes Retail** contiene **3.806 ventas ficticias** en soles. Sirve para mostrar el recorrido completo, desde la validación de un archivo hasta la consulta de indicadores por sucursal.

![Dashboard de DataPulse con ingresos, ventas y filtros](docs/capturas/dashboard.png)

[Vista móvil](docs/capturas/dashboard-movil.png) · [Vista de importación](docs/capturas/importacion.png) · [Guía de tres minutos](docs/DEMO.md)

## Demo pública

[Probar la importación real en Azure](https://gentle-hill-083b0c31e.4.azurestaticapps.net/)

Descarga la muestra de ventas, impórtala y genera un reporte CSV con totales calculados en PostgreSQL. La demo acepta el archivo de ejemplo y elimina las filas temporales al finalizar.

[Explorar la demo estática de DataPulse](https://datapulse-kevin.pages.dev/)

Filtra las ventas ficticias de Andes Retail por sucursal y trimestre, consulta los valores mensuales y descarga el CSV del período. La sección de importación muestra el resultado simulado de tres filas. Todos los cálculos se ejecutan en el navegador.

Cloudflare Pages sirve los archivos de [`portfolio-demo/`](portfolio-demo/) mediante Direct Upload. La demo pública funciona sin cuenta, API, base de datos ni servicios de fondo. La demo local de Docker permite probar la carga real de archivos y generar reportes en CSV, XLSX y PDF.

## Ejecutar la demo local

Con Docker Desktop y PowerShell 7, ejecuta desde la raíz del proyecto:

```powershell
./scripts/recruiter-demo.ps1 -CopiarClave
```

Abre [la demo local](http://localhost:3069/) y entra como `demo@datapulse.pe` con la clave del portapapeles. El script usa contenedores y volúmenes propios, y genera la clave fuera del repositorio.

1. En **Resumen**, filtra por mes y sucursal y compara los ingresos.
2. En **Importaciones**, carga [la muestra con incidencias](database/samples/errores.xlsx), valida el mapeo y descarga el detalle de los errores.
3. En **Reportes**, agrupa las ventas por sucursal y descarga CSV, XLSX o PDF.

Para trabajar con la instancia de desarrollo usa [la guía de instalación](docs/SETUP.md). Si conservas un volumen Debian previo, consulta [la migración de PostgreSQL](docs/POSTGRESQL_GUIDE.md).

## Arquitectura y pruebas

- **Next.js y React** muestran indicadores y gestionan los flujos de importación.
- **FastAPI y PostgreSQL** aplican el aislamiento por organización y conservan las ventas, los archivos y el estado de cada trabajo.
- **Redis, Celery y el dispatcher** ejecutan los trabajos en segundo plano. El estado guardado en PostgreSQL permite recuperar tareas interrumpidas.

[Diagramas y decisiones](docs/ARCHITECTURE.md) · [Contrato de la API](docs/API.md) · [Revisión de seguridad](docs/SECURITY.md) · [Comparación de alojamiento](docs/HOSTING.md)

La [CI](.github/workflows/ci.yml) ejecuta análisis estático, pruebas de frontend y backend, compilaciones, Docker local de prueba y validación de Bicep. La prueba local de carga confirmó una importación de 100.000 filas sin incidencias. La prueba de lectura sostenida completó 1.080 consultas en tres minutos con seis clientes y una latencia p95 de 203 ms. [Cómo repetir las pruebas](docs/CI_CD_GUIDE.md)

## Licencia

El código original de DataPulse se publica bajo la [licencia MIT](LICENSE).
Las dependencias conservan sus propias licencias, incluidas LGPL para fpdf2 y Psycopg, y MPL para certifi. Al redistribuir dependencias o imágenes, revisa los avisos y obligaciones de sus componentes.
