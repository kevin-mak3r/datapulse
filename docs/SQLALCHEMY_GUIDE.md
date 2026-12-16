# SQLAlchemy Core

SQLAlchemy traduce expresiones Python a SQL parametrizado. Un ORM relaciona clases con filas. Este proyecto usa Core para hacer explícitos los joins y las agregaciones sin materializar un objeto por venta. En backend/analytics_service.py `money = s.func.sum(b.c.price * b.c.units).label("income")` representa SUM(precio × unidades).

Lee query y sigue el parámetro o desde la sesión. El filtro se aplica a todas las tablas del join. `c.scalar` devuelve una celda y `c.execute(...).mappings()` produce filas con nombres. Compara el SQL del panel con docs/POSTGRESQL_GUIDE.md.
