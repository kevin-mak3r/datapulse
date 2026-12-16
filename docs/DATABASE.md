# Entidades e integridad

Lee backend/schema_v1.py en tres grupos. users se vincula con organizations mediante organization_members. sessions guarda un resumen del token y caducidad. branches, product_categories, products, customers y salespersons describen ventas. sales registra referencia y fecha comercial. sale_items guarda cantidad y precio unitario. Las fechas comerciales son DATE y los eventos TIMESTAMPTZ.

import_jobs enlaza import_files, staging e import_errors. data_quality_rules fija el máximo de unidades. saved_reports conserva filtros y report_executions los bytes. forecast_runs conserva horizonte y error. audit_logs registra mutaciones autenticadas.

La restricción UNIQUE(org,ref) protege las reejecuciones. Los índices por organización, claves externas y período aceleran consultas. El aislamiento se aplica en API y consultas. Antes de exponer a terceros, añade claves compuestas por inquilino, RLS y una cuenta de aplicación de privilegios mínimos.
