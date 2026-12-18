# Auditar indicadores con SQL

Una agregación resume varias filas. Ejecuta en DBeaver la consulta siguiente para comparar la demo con el panel sin filtros.

```sql
SELECT count(DISTINCT s.id) AS ventas, sum(i.units*i.price) AS ingresos,
 round(sum(i.units*i.price)/nullif(count(DISTINCT s.id),0),2) AS ticket
FROM sales s JOIN sale_items i ON i.sale=s.id AND i.org=s.org
JOIN organizations o ON o.id=s.org WHERE o.name='Andes Retail · DEMO';
```

Aplica EXPLAIN (ANALYZE, BUFFERS) al SELECT y añade `AND s.day >= DATE '2026-11-01'` antes del punto y coma. El índice sales_period comienza por org y day. En tablas pequeñas un recorrido secuencial puede resultar más barato. Los ingresos brutos no miden rentabilidad.

## Imagen local basada en Alpine

Compose usa PostgreSQL 17 con Alpine. Los clústeres nuevos se inicializan con ICU en-US y UTF-8, y el volumen termina en _pg_alpine. La migración desde el volumen Debian requiere un pg_dump lógico y pg_restore en un clúster nuevo. La actualización del contenedor conserva el volumen Debian previo como respaldo. Algunos órdenes de texto pueden variar por el proveedor de colación.

Para hacer una restauración, detén las escrituras, guarda un respaldo lógico privado y compara filas, secuencias y la revisión Alembic en el destino antes de cambiar el servicio. Para volver al volumen Debian hay que conservar antes cualquier escritura nueva de la base Alpine.
