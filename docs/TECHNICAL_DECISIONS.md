# Decisiones y límites

Separamos backend y frontend. En backend, main.py agrupa rutas y dependencias, db.py centraliza conexiones, schema_v1.py conserva metadatos de migración, worker.py procesa archivos y analytics_service.py integra consultas y exportaciones. Se evitó duplicar SQL en repositorios de paso. Divide el router por dominio a medida que aumente la API.

La unidad de importación inicial es un ticket con un producto. El modelo admite varios ítems, pero el importador rechaza referencias repetidas. Los catálogos se crean durante la confirmación. El histórico sigue los nombres y categorías actuales. El panel ordena productos por unidades y demás dimensiones por ingreso. Las incidencias reflejan todo el historial de la organización. Un período incompleto puede distorsionar comparaciones.

El pronóstico usa media de tres meses y validación de origen móvil. Cada uno de los tres meses de control se estima con los tres anteriores. El MAE es el promedio del valor absoluto de los errores. Siete meses consecutivos son el mínimo adoptado. Faltan intervalos de confianza y ajuste estacional.

La revisión con Trivy de la fase 5 mantiene 49 alertas altas en la API y 71 altas y una crítica en PostgreSQL. La web y Redis quedaron sin alertas altas o críticas en las imágenes medidas. CVE-2026-6653 sigue abierta para libxml2 en Debian trixie. Se conserva la familia de PostgreSQL para mantener la compatibilidad del volumen local. https://security-tracker.debian.org/tracker/CVE-2026-6653

Fase 6. PostgreSQL 17 pasó a Alpine con libxml2 2.13.9-r5. El escaneo de la imagen candidata no detectó alertas altas ni críticas. El clúster se migró por respaldo lógico y se verificaron tablas, secuencias y recuentos. Se usa ICU en-US para el clúster nuevo. La API, la web y Redis mantienen su propia evaluación de imágenes.
