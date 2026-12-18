# De una venta al panel

Business Intelligence convierte hechos como ventas en indicadores que orientan decisiones. El frontend en frontend/app/page.tsx llama a FastAPI mediante fetch con cookie HTTP-only. TanStack Query actualiza datos tras mutaciones y consulta trabajos. El API valida el usuario, asigna org desde la sesión y abre una transacción por solicitud. Los endpoints síncronos se ejecutan fuera del bucle asíncrono.

El navegador sube el archivo a /api/upload. PostgreSQL guarda sus bytes, el mapeo y estados. Redis transporta el identificador. Celery valida, espera confirmación y vuelca registros. analytics_service.py agrega en SQL. El dinero permanece Decimal en Python y NUMERIC en PostgreSQL. La interfaz redondea al presentar. Un KPI es una medida clave. Aquí el ticket promedio divide ingresos entre referencias distintas. No hay costos para estimar utilidad.

Ejercicio: importa ventas.csv en una organización vacía. Verifica dos tickets, 350,90 PEN y promedio 175,45. Filtra al 1 de diciembre de 2026 y observa 251,00.

## Recuperación de trabajos

PostgreSQL conserva el estado pendiente de las importaciones y los reportes. El servicio dispatcher reserva un intervalo de 15 segundos antes de publicar cada tarea en Redis. Una reserva vencida permite volver a publicar si el mensaje se pierde o el worker se reinicia. Los bloqueos consultivos distinguen importaciones y reportes y evitan la ejecución simultánea del mismo trabajo.

La validación interrumpida vuelve a procesar el archivo. La confirmación continúa desde el siguiente lote sin confirmar, porque las ventas y el avance se guardan en la misma transacción. Un reporte terminado conserva su contenido si la tarea se entrega de nuevo. Un error permanente se registra como FAILED y requiere corregir el problema antes de solicitar el trabajo otra vez.

En Compose, revisa el servicio dispatcher junto con la API y el worker. La [plantilla de Azure](AZURE.md) incluye los tres procesos, Azure Managed Redis y un job separado para las migraciones.
