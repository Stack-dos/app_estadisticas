"""Las dos capas que atraviesa todo pedido antes de llegar a un endpoint (US-236).

    pedido -> MiddlewareAccion (correlation_id, log, red de seguridad) -> MiddlewareToken (401) -> endpoint

Estan escritos en ASGI puro (una clase con `__call__(scope, receive, send)`) y no con `BaseHTTPMiddleware`: ese corre
el endpoint en otra tarea y complica pasar la `ContextVar` del correlation_id.
"""

import secrets
import time
from collections.abc import Collection

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from infraestructura.api.errores import CODIGO_TOKEN_INVALIDO, respuesta_error, respuesta_error_inesperado
from infraestructura.logger import get_logger
from infraestructura.observabilidad import nueva_accion

logger = get_logger(__name__)

HEADER_CORRELATION_ID = "X-Correlation-ID"


class MiddlewareAccion:
    """Cada pedido es una accion del usuario (ADR-011): abre su correlation_id y loguea el inicio y el fin.

    Tambien es la frontera de errores: una excepcion que nadie manejo sale como 500 sin traceback.
    """

    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":  # "lifespan" (arranque y apagado) no es un pedido
            await self._app(scope, receive, send)
            return
        # Sin los parametros de la URL (`?texto=...`): pueden traer el nombre de un jugador
        nombre = f"{scope['method']} {scope['path']}"
        with nueva_accion(nombre) as accion:
            estado: int | None = None

            async def enviar(mensaje: Message) -> None:
                nonlocal estado
                if mensaje["type"] == "http.response.start":
                    estado = mensaje["status"]
                    MutableHeaders(scope=mensaje)[HEADER_CORRELATION_ID] = accion.correlation_id
                await send(mensaje)

            logger.info("Inicio de %s", nombre, extra={"evento": "accion_inicio"})
            inicio = time.perf_counter()
            try:
                await self._app(scope, receive, enviar)
            except Exception as error:
                respuesta = respuesta_error_inesperado(error)
                if estado is None:  # si la respuesta ya habia empezado, no se puede cambiar
                    await respuesta(scope, receive, enviar)
            duracion_ms = round((time.perf_counter() - inicio) * 1000, 1)
            logger.info(
                "Fin de %s: %s",
                nombre,
                estado,
                extra={"evento": "accion_fin", "estado_http": estado, "duracion_ms": duracion_ms},
            )


class MiddlewareToken:
    """Rechaza con 401 todo pedido sin `Authorization: Bearer <token>` (AC3).

    Va en un middleware y no en cada endpoint: uno nuevo nace protegido aunque quien lo escribe se olvide.
    """

    def __init__(self, app: ASGIApp, token: str, rutas_publicas: Collection[str] = ()) -> None:
        self._app = app
        self._esperado = f"Bearer {token}".encode()
        self._rutas_publicas = frozenset(rutas_publicas)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"] not in self._rutas_publicas:
            recibido = Headers(scope=scope).get("authorization", "")
            # compare_digest tarda lo mismo acierte o no: midiendo tiempos no se puede adivinar el token
            if not secrets.compare_digest(recibido.encode("latin-1"), self._esperado):
                logger.warning("Pedido sin token valido", extra={"evento": CODIGO_TOKEN_INVALIDO})
                await respuesta_error(401, CODIGO_TOKEN_INVALIDO, "No autorizado.")(scope, receive, send)
                return
        await self._app(scope, receive, send)
