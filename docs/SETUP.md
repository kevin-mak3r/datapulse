# Inicio y diagnóstico

Desde PowerShell 7 en la raíz ejecuta `./scripts/start.ps1`. El script genera secretos aleatorios solo si falta .env, construye los cinco servicios, espera salud y carga la demo. Si .env ya existe conserva sus claves. Evita cambiar DB_PASSWORD con un volumen inicializado. Ejecuta `./scripts/demo.ps1` para copiar solo la contraseña demo al portapapeles y entra con demo@datapulse.pe en http://localhost:3066. Registra otra cuenta para experimentar sin mezclar las ventas demo.

`docker compose ps` muestra salud. `docker compose logs --tail 60 worker api` explica un fallo. `docker compose stop` conserva los datos. `docker compose start` vuelve a arrancar. Los puertos de loopback son 3066, 8066, 55436 y 6386. No uses down -v.

Para desarrollar en Windows usa `python -m venv .venv`, `.venv/Scripts/python -m pip install -r backend/requirements.lock` y `npm ci --prefix frontend`. Con Compose activo, desde backend ejecuta `../.venv/Scripts/python -m pytest -q`. RESTART_TEST=1 interrumpe el worker y solo debe utilizarse en pruebas sin otros trabajos. Desde frontend ejecuta `node e2e.cjs` con Edge instalado. La prueba carga y cancela un XLSX en la demo.
