import azure.functions as func

from portfolio import app

handler = func.AsgiMiddleware(app)


async def main(req: func.HttpRequest, context: func.Context) -> func.HttpResponse:
    return await handler.handle_async(req, context)
