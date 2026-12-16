# Procesamiento y recuperación

Celery distribuye tareas. Una cola reúne mensajes pendientes. Redis actúa como broker y un worker es el proceso que consume mensajes. En backend/main.py `ingest.delay(j)` publica el identificador después del commit. En backend/worker.py ingest toma un bloqueo consultivo por trabajo. Si falla la conexión a PostgreSQL se permiten tres reintentos separados por cinco segundos.

La idempotencia permite repetir una operación sin duplicar el efecto. Cada lote inserta ventas y elimina staging dentro de la misma transacción. Tras un corte, Reanudar vuelve a publicar el identificador. VALIDATING reconstruye staging. PROCESSING continúa por las filas pendientes. La entrega tardía y el tiempo de visibilidad de 300 segundos complementan esta recuperación. No hay una transacción distribuida entre PostgreSQL y Redis. Ante un fallo de publicación revisa trabajos pendientes.

Observa `docker compose logs -f worker`. Consulta https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html.
