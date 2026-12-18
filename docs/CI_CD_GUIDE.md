# Integración y entrega

CI comprueba automáticamente cada cambio. .github/workflows/ci.yml instala Python y Node, ejecuta Ruff, ESLint, build, TypeScript, Docker, Pytest y compilación Bicep. El runner es efímero. Las pruebas de integración requieren API y worker activos. Un fallo bloquea la secuencia.

CD prepara una entrega repetible. manual.yml usa workflow_dispatch, rama main, entorno production, variable ENABLE_AZURE con valor approved y OIDC. Está desactivado por defecto. Configura revisores obligatorios externamente, AZURE_GROUP, identificadores del principal, tenant, suscripción y el secreto AZURE_PARAMETERS con parámetros ARM. El flujo aplica main.bicep con una imagen de backend existente. Prepara la infraestructura con deployApps=false y espera el resultado de dp-migrate antes de habilitar las apps. Consulta la [secuencia para Azure](AZURE.md).

## Pruebas del frontend y carga aislada

Desde frontend, npm test ejecuta las pruebas de React con Vitest y mide la cobertura de app. La CI exige 75 % de líneas y 80 % de ramas. Las pruebas simulan la API y cubren la portada, los formularios y las acciones del panel.

Con una instancia de prueba en loopback y una organización ficticia, ejecuta python scripts/load_import.py --api http://127.0.0.1:8068/api/. El comando crea una organización, importa exactamente 100.000 filas y comprueba el total, la cantidad y las incidencias. La instancia aislada requiere puertos y volúmenes distintos de los de desarrollo.
