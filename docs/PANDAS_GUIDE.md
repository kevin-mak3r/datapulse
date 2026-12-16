# DataFrames y precisión

Un DataFrame es una tabla en memoria con columnas etiquetadas. En backend/worker.py pd.read_csv usa chunksize y dtype=str para conservar referencias con ceros. pd.read_excel limita la vista previa a seis filas. El worker recorre la primera hoja con OpenPyXL en modo read_only y convierte lotes a DataFrame. `df.referencia.duplicated()` marca repeticiones locales. La tabla staging detecta coincidencias entre lotes.

Se recortan espacios antes de convertir a enteros, date y Decimal. Un precio con más de dos decimales se rechaza. En analytics_service.py la comparación agrupa meses ya agregados por SQL y busca el período calendario anterior. Si falta, se omite la variación. Practica cambiando el encabezado fecha por Date y asígnalo en la vista previa.
