# Conexión de desarrollo

Crea una conexión PostgreSQL con host 127.0.0.1, puerto 55436, base datapulse_db y usuario datapulse. Copia DB_PASSWORD desde .env local sin publicarla. Prueba la conexión. En Schemas → public → Tables abre sales y sale_items. Trabaja en modo de solo lectura para los ejercicios.

Si no conecta, revisa `docker compose ps db` y `docker compose exec db pg_isready -U datapulse -d datapulse_db`. El nombre db funciona dentro de Compose. Desde Windows usa el puerto publicado. No cambies ninguna conexión de otros proyectos.
