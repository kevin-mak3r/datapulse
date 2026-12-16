# Versionar el esquema

Alembic registra revisiones de la base. backend/alembic/env.py abre una transacción con el motor de db.py. La revisión 001 materializa el esquema inicial congelado en schema_v1.py. Ejecuta `docker compose exec api alembic current` y `docker compose exec api alembic history`.

Para un cambio posterior crea otra revisión numerada con down_revision igual a 001. Implementa upgrade y downgrade usando op, ensaya sobre una copia descartable y revisa los datos antes de aplicar. `docker compose exec api alembic upgrade head` aplica solo revisiones pendientes. No edites una revisión ya aplicada ni pruebes el downgrade inicial en una base con información.
