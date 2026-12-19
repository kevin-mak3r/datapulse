# Backend privado en Azure

La [plantilla Bicep](../infrastructure/azure/main.bicep) prepara tres procesos de Container Apps en el perfil Consumption. La API escala de cero a dos réplicas y se alcanza desde la red virtual por HTTPS. El worker de Celery y el dispatcher conservan una réplica cada uno y carecen de ingress. El dispatcher recupera los trabajos pendientes registrados en PostgreSQL.

PostgreSQL Flexible Server 17 usa una subred delegada y DNS privado. Azure Managed Redis usa Balanced B0 de un nodo, el modo `NoCluster`, TLS en el puerto 10000 y la política `NoEviction`. Redis tiene acceso público deshabilitado. El B0 de un nodo se eligió para una prueba privada y carece de SLA de alta disponibilidad. El broker utiliza su nombre oficial por TLS a través de Private Link. Container Apps guarda las URLs de conexión como secretos y PostgreSQL exige `verify-full`. Las importaciones y reportes se guardan en PostgreSQL, por lo que la plantilla prescinde del contenedor Blob anterior. [Red privada de PostgreSQL](https://learn.microsoft.com/azure/postgresql/flexible-server/concepts-networking-private) · [Private Link de Redis](https://learn.microsoft.com/azure/redis/private-link) · [Ingress de Container Apps](https://learn.microsoft.com/azure/container-apps/ingress-overview)

## Validación local

Bicep 0.50.24 pasó el lint y compiló el ARM. La revisión del JSON comprobó la topología privada, las referencias a secretos, los límites de réplicas, el DNS y la separación de la migración. En Docker, Alembic migró PostgreSQL mediante TLS y Celery publicó una tarea en Redis mediante TLS. Ambos clientes rechazaron el certificado cuando el nombre de host no coincidía. La validación del proveedor de Azure, la disponibilidad de los SKU y la resolución DNS dentro de Azure quedan para la futura puesta en marcha.

## Secuencia de una futura puesta en marcha

1. Confirma la suscripción, los proveedores de recursos y la disponibilidad de B0, B1ms y PostgreSQL 17 en East US 2. Usa un grupo nuevo para esta topología privada. Si importas datos, primero respalda el clúster local y comprueba la restauración lógica en el destino.
2. Prepara una imagen del `backend/Dockerfile`. Usa una referencia inmutable por digest que Container Apps pueda descargar. La plantilla actual presupone un registro accesible sin autenticación. Un registro privado requerirá configurar su identidad y permisos de extracción.
3. Prepara fuera del repositorio un archivo de parámetros ARM con `apiImage`, `pgPassword`, `webOrigin` y `deployApps=false`. Deja `location` en `eastus2` si quieres usar esta estimación. `pgPassword` es un parámetro seguro. `webOrigin` debe ser el origen HTTPS del cliente autenticado, sin ruta ni barra final. Conserva la cookie de sesión `SameSite=Strict` usando un cliente del mismo sitio o un proxy del mismo origen.
4. Cuando autorices la puesta en marcha, valida el plan con `az deployment group what-if` usando esos parámetros. Aplica la plantilla con `deployApps=false`, inicia `dp-migrate` una vez y verifica que la ejecución de `alembic upgrade head` terminó con estado `Succeeded`.
5. Aplica la plantilla con `deployApps=true`. Consulta `apiFqdn` y prueba `/api/health` desde la red virtual. Después valida sesión, importación y reporte. Para una actualización posterior, verifica la compatibilidad de la migración con las revisiones activas antes de iniciar el job. El valor `false` omite las apps de la plantilla y no retira apps existentes en un despliegue incremental.

El flujo manual de GitHub solo aplica la plantilla con los parámetros proporcionados. La ejecución y aprobación de la migración ocurre entre ambas aplicaciones. La demo pública de Cloudflare Pages es independiente.

## Estimación en East US 2

Precios orientativos de lista en USD, con 730 horas al mes, sin impuestos, créditos promocionales ni descuentos. La cifra exacta depende de la suscripción y del uso. [Azure Retail Prices API](https://learn.microsoft.com/rest/api/cost-management/retail-prices/azure-retail-prices)

| Concepto | Tarifa de referencia | USD al mes |
| --- | ---: | ---: |
| PostgreSQL B1ms | 0,017 por hora | 12,41 |
| Disco PostgreSQL de 32 GiB | 0,115 por GiB al mes | 3,68 |
| Azure Managed Redis B0, un nodo | 0,016 por hora | 11,68 |
| Private Endpoint de Redis | 0,01 por hora | 7,30 |
| Tres zonas DNS privadas | 0,50 por zona al mes | 1,50 |
| Standard Load Balancer del entorno | 0,025 por hora para las primeras cinco reglas | 18,25 |
| IPv4 estándar de salida | 0,005 por hora | 3,65 |
| **Infraestructura fija estimada** | | **58,47** |

El entorno interno de perfiles de carga agrega un balanceador estándar y una IP pública de salida administrados por Azure. Esa IP sirve para tráfico saliente. [Recursos de red administrados](https://learn.microsoft.com/azure/container-apps/custom-virtual-networks#managed-resources) · [Balanceador](https://azure.microsoft.com/pricing/details/load-balancer/) · [Private Link](https://azure.microsoft.com/pricing/details/private-link/) · [Azure DNS](https://azure.microsoft.com/pricing/details/dns/)

| Escenario | Container Apps | Total estimado |
| --- | ---: | ---: |
| API a 0,5 vCPU y 1 GiB durante 30 horas de réplica. Worker de 0,5 vCPU y dispatcher de 0,25 vCPU activos un 10 % del mes y elegibles para tarifa inactiva el resto. | 18,10 USD | **76,57 USD** |
| Mismas 30 horas de réplica de API. Worker y dispatcher contabilizados como activos las 730 horas. | 55,35 USD | **113,82 USD** |

Cálculo con las franquicias mensuales de la suscripción disponibles para este proyecto, 180.000 vCPU-s y 360.000 GiB-s. Tarifas de Consumption usadas en la estimación de 0,000024 USD por vCPU-s activo, 0,000003 USD por vCPU-s inactivo y 0,000003 USD por GiB-s. En el escenario de bajo tráfico, la fórmula aplica primero la franquicia de CPU al uso activo. Las 30 horas de la API son horas de réplica acumuladas. El dispatcher consulta PostgreSQL continuamente, por lo que Azure determina si una réplica califica como inactiva. Cualquier uso de la franquicia por otros proyectos incrementa el costo. [Facturación de Container Apps](https://learn.microsoft.com/azure/container-apps/billing) · [Precios de Container Apps](https://azure.microsoft.com/pricing/details/container-apps/) · [Managed Redis](https://azure.microsoft.com/pricing/details/managed-redis/) · [PostgreSQL Flexible Server](https://azure.microsoft.com/pricing/details/postgresql/flexible-server/)

Presupuesta aparte la ingesta facturable de logs, consultas DNS, bytes procesados por Private Link y el balanceador, transferencia saliente, copias de PostgreSQL por encima de lo incluido, almacenamiento de imágenes y ejecuciones del job. Con la tarifa consultada para Log Analytics, 1 GB facturable añadiría alrededor de 2,76 USD. [Precios de Azure Monitor](https://azure.microsoft.com/pricing/details/monitor/)

## Demo funcional de portafolio en Azure

El punto de entrada `portfolio:app` sirve la página y la API desde el mismo dominio. La demo admite el CSV ficticio que se descarga en la página, aplica el procesador habitual y calcula el reporte con PostgreSQL. Cada importación usa una organización temporal dentro de una transacción que se revierte al devolver el reporte. El acceso público queda limitado a la muestra incluida.

La demo usa Azure Static Web Apps Free, con Python 3.11 en una función HTTP administrada y PostgreSQL en Neon Free. La página y la API comparten origen. La aplicación guarda `PORTFOLIO_DEMO=1` y `DATABASE_URL` en su configuración de servidor. La configuración administrada de Python usa PYTHON_ISOLATE_WORKER_DEPENDENCIES=1. La conexión exige TLS con verificación del certificado y la base de demo tiene las migraciones de Alembic aplicadas.

Para preparar un paquete a partir de un commit, ejecuta `./scripts/package-azure-portfolio.ps1 -Destination <carpeta-nueva>`. Publica las carpetas `site` y `api` con el cliente oficial de Static Web Apps. Omite la compilación del sitio y habilita la compilación de la API. El paquete se genera desde Git y el token de despliegue se proporciona fuera del repositorio.

La demo usa una conexión a la base a la vez y limita las importaciones para ajustarse al uso de portafolio. El entorno de Docker conserva la API y sus procesos en segundo plano.
