import logging
import os
import sys
from functools import lru_cache
from pathlib import Path

import azure.functions as func


@lru_cache(maxsize=1)
def middleware():
    app_root = str(Path(__file__).resolve().parents[1])
    if app_root not in sys.path:
        sys.path.insert(0, app_root)

    dependencies = str(Path(app_root) / ".python_packages/lib/site-packages")
    if dependencies in sys.path:
        sys.path.remove(dependencies)
    sys.path.insert(0, dependencies)

    from portfolio import app

    return func.AsgiMiddleware(app)


async def main(req: func.HttpRequest, context: func.Context) -> func.HttpResponse:
    if os.getenv("PORTFOLIO_DEMO") != "1" or not os.getenv("DATABASE_URL"):
        return func.HttpResponse("Falta la configuración de la API.", status_code=503)

    try:
        handler = middleware()
    except Exception as error:
        logging.error("Portfolio initialization failed (%s)", type(error).__name__)
        return func.HttpResponse("La API de DataPulse no pudo iniciarse.", status_code=503)

    return await handler.handle_async(req, context)
