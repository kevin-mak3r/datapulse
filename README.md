# DataPulse · Inteligencia comercial

Panel local de ventas en soles para varias organizaciones. La demo contiene 3.806 tickets ficticios entre enero de 2025 y noviembre de 2026. El panel calcula ingresos, volumen y ticket medio sobre PostgreSQL.

## Entrar en la demo

Desde PowerShell 7, con Docker Desktop iniciado:

```powershell
cd D:\Repositorio\OWN-PROYECT\06-DataPulse
./scripts/start.ps1
./scripts/demo.ps1
```

Si los servicios ya están saludables basta el último comando para copiar la contraseña local. Abre [DataPulse](http://localhost:3066), selecciona Iniciar sesión, escribe **demo@datapulse.pe** y pega la contraseña. También puedes consultar DEMO_PASSWORD en .env. No compartas ese archivo. [API interactiva](http://localhost:8066/docs) · [Salud](http://localhost:8066/api/health).

## Primera práctica

1. Registra otra cuenta para crear una organización vacía. Abre Importaciones y elige database/samples/errores.xlsx. Comprueba las nueve asignaciones y valida.
2. Revisa cuatro errores y descarga el CSV de incidencias. Confirma las dos filas válidas. El estado pasa a COMPLETED.
3. En Resumen comprueba S/ 350,90 en dos ventas. Filtra hasta 2026-12-01 para ver S/ 251,00. Genera un reporte por sucursal y descárgalo.
4. Vuelve a cargar ventas.csv en esa cuenta. Sus dos referencias ya existen. En la demo, calcula un pronóstico con el historial completo.

## Guía de lectura

- [Instalación](docs/SETUP.md) · [Entorno](docs/ENVIRONMENT_REPORT.md) · [Estado y pruebas](PROJECT_STATUS.md)
- [Arquitectura](docs/ARCHITECTURE.md) · [Decisiones](docs/TECHNICAL_DECISIONS.md) · [API](docs/API.md)
- [Python](docs/PYTHON_FUNDAMENTALS.md) · [FastAPI](docs/FASTAPI_LEARNING_GUIDE.md) · [SQLAlchemy](docs/SQLALCHEMY_GUIDE.md) · [Alembic](docs/ALEMBIC_GUIDE.md)
- [Base de datos](docs/DATABASE.md) · [SQL](docs/POSTGRESQL_GUIDE.md) · [DBeaver](docs/DBEAVER_GUIDE.md)
- [Pandas](docs/PANDAS_GUIDE.md) · [Importación](docs/DATA_PROCESSING_GUIDE.md) · [Celery](docs/CELERY_REDIS_GUIDE.md)
- [Azure](docs/AZURE_FUNDAMENTALS.md) · [Presupuesto y despliegue](docs/AZURE_DEPLOYMENT_GUIDE.md) · [CI/CD](docs/CI_CD_GUIDE.md)

Usa `docker compose stop` para detener el proyecto sin borrar los volúmenes. El entorno de desarrollo es local. Los flujos de Azure requieren aprobación expresa.
