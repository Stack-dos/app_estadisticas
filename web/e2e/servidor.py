"""Levanta la app para los tests E2E (US-238): la API real y el front ya compilado, en la misma direccion.

    cd web && npm run build && npm run e2e  # Playwright lo arranca y lo cierra solo

Es lo que va a hacer la ventana de escritorio (US-242), con dos cambios: el puerto y el token son fijos, y la carpeta
del usuario es una temporal. Asi la base, la sesion y los logs van ahi, y nunca a `~/.statspro/`.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
PUERTO = int(sys.argv[1])
# Se vacia al arrancar y no al salir: en Windows, Playwright corta este proceso de golpe
CARPETA = Path(tempfile.gettempdir()) / f"statspro-e2e-{PUERTO}"
shutil.rmtree(CARPETA, ignore_errors=True)
CARPETA.mkdir()
# Antes de importar la app: `config/rutas.py` arma sus rutas al cargarse, a partir de la carpeta del usuario
os.environ["USERPROFILE"] = os.environ["HOME"] = str(CARPETA)
sys.path.insert(0, str(WEB.parent / "src"))

import uvicorn  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402
from starlette.types import Receive, Scope, Send  # noqa: E402

from aplicacion.servicios.session_manager import SessionManager  # noqa: E402
from infraestructura.api.app import crear_api  # noqa: E402
from infraestructura.api.contexto import ContextoApi  # noqa: E402
from infraestructura.persistencia.json_sesion_almacen import JsonSesionAlmacen  # noqa: E402
from infraestructura.security.password_hasher import Pbkdf2PasswordHasher  # noqa: E402

TOKEN = "token-e2e"  # noqa: S105 (solo existe mientras corren los tests)


def crear_app() -> FastAPI:
    """La API en `/api` y los archivos de `out/` en el resto. La API va afuera de `/api`: ella ya pone ese prefijo."""
    almacen = JsonSesionAlmacen(CARPETA / "session.json")
    # Una sola iteracion: la contraseña de un test no hay que protegerla, y asi cada login es instantaneo
    hasher = Pbkdf2PasswordHasher(iteraciones=1)
    api = crear_api(ContextoApi(str(CARPETA / "e2e.db"), hasher, almacen, SessionManager(almacen)), TOKEN)
    app = FastAPI(lifespan=lambda _: api.router.lifespan_context(api), docs_url=None, openapi_url=None)
    archivos = StaticFiles(directory=WEB / "out", html=True)

    async def repartir(scope: Scope, receive: Receive, send: Send) -> None:
        destino = api if scope["path"].startswith("/api/") else archivos
        await destino(scope, receive, send)

    app.mount("/", repartir)
    return app


if __name__ == "__main__":
    uvicorn.run(crear_app(), host="127.0.0.1", port=PUERTO, log_level="warning")
