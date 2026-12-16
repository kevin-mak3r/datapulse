# FastAPI y Pydantic

FastAPI convierte funciones Python en rutas HTTP y genera OpenAPI. Pydantic valida tipos al entrar. En backend/main.py el modelo Login declara `email: EmailStr` y restringe el largo de contraseña. Cambia el correo por una cadena sin arroba en Swagger para observar el 422.

`DB = Depends(conn, scope="function")` inyecta una conexión. conn usa engine.begin para confirmar al finalizar la función o revertir si hay una excepción. auth obtiene usuario y rol de la cookie. Nunca aceptes org directamente en una consulta de ventas. El middleware asíncrono delega con await y los procesos masivos pasan a Celery.

Referencia: https://fastapi.tiangolo.com/tutorial/dependencies/
