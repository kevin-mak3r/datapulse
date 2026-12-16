# Servicios administrados

Azure ofrece infraestructura y servicios administrados con cobro por uso o capacidad. App Service simplifica hospedar FastAPI por HTTP, pero Celery necesita otro proceso permanente. Container Apps ejecuta contenedores y permite separar web, API y worker con escalado independiente. Se elige Container Apps para reutilizar las imágenes y evitar operar dos plataformas de cómputo.

Flexible Server ejecuta PostgreSQL. Azure Managed Redis transportaría tareas con TLS sin clustering. Blob Storage almacena objetos privados. Key Vault gestiona secretos y las identidades administradas evitan contraseñas de aplicación para servicios compatibles. Azure Monitor concentra señales, Log Analytics conserva registros y Application Insights permite instrumentar peticiones. Crear el recurso por sí solo no instrumenta el código.

Lee infrastructure/azure/main.bicep. La condición kind == 'worker' deja el worker sin entrada pública y conserva una réplica mínima. Referencia: https://learn.microsoft.com/azure/container-apps/scale-app.
