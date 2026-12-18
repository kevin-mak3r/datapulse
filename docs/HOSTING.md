# Opciones de alojamiento para DataPulse

Consulta de planes oficiales del 17 de diciembre de 2026. Las cuotas dependen del plan y pueden cambiar.

| Opción | Qué probaría | Límites para DataPulse |
| --- | --- | --- |
| Azure | Container Apps para API, worker y dispatcher, con PostgreSQL Flexible Server y Azure Managed Redis. | Consumo incluye 180.000 segundos de vCPU y 360.000 segundos de GiB al mes por suscripción. Un worker activo de 0,5 vCPU y 1 GiB consume esa franquicia en unas 100 horas. La oferta elegible de PostgreSQL cubre hasta 750 horas y 32 GB al mes durante 12 meses. La [estimación detallada](AZURE.md) incluye Redis, PostgreSQL y la red privada. |
| Render Free, Neon Free y Upstash Free | Vista de prueba con la API HTTP, PostgreSQL y Redis administrado. | Render ofrece 750 horas web compartidas y suspende tras 15 minutos sin tráfico. El plan gratuito no cubre un worker dedicado. Neon ofrece 1 GB y 100 horas CU al mes por proyecto. Upstash anuncia 500.000 comandos mensuales en su plan gratuito. Habría que validar el transporte de Celery y el consumo del dispatcher. |
| Cloudflare Pages | [Demo estática de portafolio](https://datapulse-kevin.pages.dev/) con datos ficticios. | La versión estática calcula las métricas y genera el CSV en el navegador. La importación real y los reportes dependen de la API, PostgreSQL y los procesos de fondo. |

**Recomendación para el portafolio.** Mantener la demo completa en Docker local para entrevistas. Compartir la demo estática para una visita rápida desde el portafolio. La [plantilla de Azure](AZURE.md) prepara el backend privado con el dispatcher y Azure Managed Redis.

La plantilla usa Azure Managed Redis Balanced B0. El cálculo depende de la región, el tipo de red y el estado activo o inactivo de las réplicas.

- [Facturación de Container Apps](https://learn.microsoft.com/azure/container-apps/billing) · [PostgreSQL Flexible Server](https://azure.microsoft.com/en-us/products/postgresql/) · [Retirada de Azure Cache for Redis](https://learn.microsoft.com/azure/azure-cache-for-redis/retirement-faq)
- [Render Free](https://render.com/docs/free) · [Neon](https://neon.com/pricing) · [Upstash Redis](https://upstash.com/pricing/redis)
- [Cloudflare Pages y Next.js estático](https://developers.cloudflare.com/pages/framework-guides/nextjs/deploy-a-static-nextjs-site/)
