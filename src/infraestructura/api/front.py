"""Sirve el front compilado en la misma direccion que la API (US-242).

    /api/*     -> la API, que pide el token
    lo demas   -> los archivos de `web/out`, sin token: el navegador los pide solo y no sabe mandarlo

Los archivos son iguales para todos y no tienen datos del usuario. Los datos salen siempre de `/api`.
"""

import mimetypes
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.types import Receive, Scope, Send

# En Windows los tipos salen del registro, y otro programa puede haberlos cambiado: con un tipo equivocado el navegador
# rechaza el archivo y la pantalla queda en blanco
for _tipo, _extension in (("text/javascript", ".js"), ("text/css", ".css"), ("image/svg+xml", ".svg")):
    mimetypes.add_type(_tipo, _extension)


def agregar_front(api: FastAPI, carpeta: Path) -> FastAPI:
    """
    Junta la API y el front en una sola app.

    Args:
        api (FastAPI): La app de `crear_api`. Ya pone el prefijo `/api` en sus rutas.
        carpeta (Path): Lo que deja `npm run build`.

    Raises:
        RuntimeError: Si la carpeta no existe.

    Returns:
        FastAPI: La app para `ServidorLocal`. Comparte el `state` de la API: ahi queda el error si no arranca.
    """
    archivos = StaticFiles(directory=carpeta, html=True)

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI) -> AsyncIterator[None]:
        async with api.router.lifespan_context(api):  # el arranque de la API: migra la base y restaura la sesion
            yield

    app = FastAPI(lifespan=ciclo_de_vida, docs_url=None, redoc_url=None, openapi_url=None)
    app.state = api.state

    async def repartir(scope: Scope, receive: Receive, send: Send) -> None:
        destino = api if scope["path"].startswith("/api/") else archivos
        await destino(scope, receive, send)

    app.mount("/", repartir)
    return app
