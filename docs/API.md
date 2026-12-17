# Recorrido por la API

Abre http://localhost:8066/docs y usa POST /api/login con email y password. La cookie dp dura ocho horas. GET /api/me devuelve organización activa, permisos, catálogos y campos. POST /api/switch?org=ID selecciona una membresía existente. Un administrador asigna el rol de otra cuenta registrada desde Usuarios y roles. Un lector puede consultar y exportar.

Envía multipart con campo file a POST /api/upload. Con el id recibido usa POST /api/jobs/{id}/validate y un objeto JSON que asocie cada campo a su encabezado. Consulta GET /api/jobs hasta READY. Confirma con POST /api/jobs/{id}/confirm y cuerpo {}. GET /api/errors/{id}?download=true exporta incidencias. GET /api/metrics?start=2026-01-01&end=2026-01-31 calcula enero. POST /api/report?by=branches&format=xlsx admite filtros JSON. Consulta /api/reports y descarga /api/reports/{id}.

401 indica sesión ausente, 403 falta de permisos, 409 conflicto de integridad y 422 tipos incorrectos. La API solo acepta el origen web configurado. Usa localhost en ambas URLs.

La API guarda las solicitudes de importación y reporte antes de que el servicio dispatcher las publique en Redis. Si Redis deja de responder, los trabajos pendientes se pueden recuperar cuando vuelve el servicio. La descarga devuelve 409 mientras el reporte solicitado por un miembro de su organización carece de contenido terminado. Una organización ajena recibe 403.
