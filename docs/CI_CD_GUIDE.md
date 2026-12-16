# Integración y entrega

CI comprueba automáticamente cada cambio. .github/workflows/ci.yml instala Python y Node, ejecuta Ruff, ESLint, build, TypeScript, Docker, Pytest y compilación Bicep. El runner es efímero. Las pruebas de integración requieren API y worker activos. Un fallo bloquea la secuencia.

CD prepara una entrega repetible. manual.yml usa workflow_dispatch, rama main, entorno production, variable ENABLE_AZURE con valor approved y OIDC. Está desactivado por defecto. Configura revisores obligatorios externamente, AZURE_GROUP, identificadores del principal, tenant, suscripción y el secreto AZURE_PARAMETERS con parámetros ARM. El flujo solo aplica main.bicep y presupone broker e imágenes existentes. No hay publicación ni ejecución remota verificada.
