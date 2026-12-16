# Contrato de importación

Usa database/samples/ventas.csv o ventas.xlsx. La primera fila contiene referencia, fecha, sucursal, categoria, producto, vendedor, cliente, cantidad y precio. Cada fila representa un ticket de un producto. Usa fecha ISO YYYY-MM-DD, cantidad entera positiva y precio unitario positivo en soles con punto decimal. Un producto pertenece a una categoría dentro de su organización.

DRAFT conserva el archivo. PENDING espera validación. VALIDATING escribe staging y errores. READY requiere confirmación. PROCESSING guarda lotes y COMPLETED concluye. Al cancelar, los lotes confirmados se conservan. Para repetir un archivo fallido vuelve a cargarlo. Se deduplica por referencia. Las filas con errores no se insertan.

Límites locales por defecto: 10 MiB, 100.000 filas, 500 registros por lote, 80 columnas y 80 MB expandidos para XLSX. El original acotado reside en memoria y BYTEA. Las exportaciones agrupadas se construyen en el worker. Antes de ampliar límites define retención, análisis antimalware y almacenamiento de objetos.
