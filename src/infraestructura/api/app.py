"""Crea la API local de StatsPro con FastAPI (US-236, ADR-014).

La API es un adaptador de entrada, igual que las pantallas de Flet: traduce un pedido HTTP a la llamada de un caso de
uso, y su resultado a JSON. No tiene reglas de negocio.
"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import Depends, FastAPI
from fastapi.middleware import Middleware
from fastapi.routing import APIRoute
from fastapi.security import HTTPBearer

from config.version import VERSION
from infraestructura.api.contexto import ContextoApi, crear_gestor_db, exigir_sesion
from infraestructura.api.errores import ErrorRespuesta, registrar_manejadores
from infraestructura.api.middlewares import MiddlewareAccion, MiddlewareToken
from infraestructura.api.rutas import clubes, importacion, jugadores, partidos, sesion, torneos, version
from infraestructura.composicion import restaurar_sesion
from infraestructura.logger import get_logger
from infraestructura.observabilidad import nueva_accion

logger = get_logger(__name__)

# Exigen un usuario logueado, como las pantallas internas de la GUI
ROUTERS_CON_SESION = (
    clubes.router,
    jugadores.router,
    torneos.competencias,
    torneos.categorias,
    torneos.inscripciones,
    partidos.router,
    importacion.router,
)
RUTA_DOCS = "/docs"
RUTA_OPENAPI = "/openapi.json"
# Para la documentacion: cualquier endpoint puede devolver estos errores, siempre con la misma forma
# Con descripcion propia: la que pone FastAPI sale de Python y cambia con su version (el 422, en la 3.13)
RESPUESTAS_ERROR: dict[int | str, dict[str, Any]] = {
    estado: {"model": ErrorRespuesta, "description": descripcion}
    for estado, descripcion in {
        401: "Falta el token o la sesión",
        404: "No existe",
        409: "Choca con algo que ya está guardado",
        422: "Un dato no sirve",
        500: "Error inesperado",
        503: "La base no pudo guardar",
    }.items()
}


def _preparar(contexto: ContextoApi) -> None:
    """Migra la base, recrea las vistas y restaura la sesion recordada: lo mismo que hace la GUI al abrir."""
    os.makedirs(os.path.dirname(contexto.ruta_db), exist_ok=True)
    db = crear_gestor_db(contexto.ruta_db)
    try:
        conexion = db.connect()
        db.inicializar_schema()
        restaurar_sesion(conexion, contexto.almacen, contexto.sesion)
    finally:
        db.close_connection()


@asynccontextmanager
async def _ciclo_de_vida(app: FastAPI) -> AsyncIterator[None]:
    """Lo que esta antes del `yield` corre una vez, antes de aceptar el primer pedido."""
    with nueva_accion("arranque"):
        try:
            _preparar(app.state.contexto)
        except Exception as error:
            app.state.error_arranque = error  # lo lee `ServidorLocal`: uvicorn solo avisa que no arranco
            raise
    yield


def crear_api(contexto: ContextoApi, token: str, *, con_docs: bool = False) -> FastAPI:
    """
    Arma la aplicacion FastAPI con sus rutas, sus middlewares y su manejo de errores.

    Args:
        contexto (ContextoApi): La base, el hasher y la sesion con los que trabaja.
        token (str): El token que tiene que traer cada pedido.
        con_docs (bool): Publica la documentacion interactiva en `/docs`, sin token. Solo para desarrollo.

    Returns:
        FastAPI: La app, lista para uvicorn o para el `TestClient`.
    """
    app = FastAPI(
        title="StatsPro API",
        version=VERSION,
        lifespan=_ciclo_de_vida,
        docs_url=RUTA_DOCS if con_docs else None,
        redoc_url=None,
        openapi_url=RUTA_OPENAPI if con_docs else None,
        responses=RESPUESTAS_ERROR,
        # Solo para que /docs muestre el boton "Authorize": quien rechaza es MiddlewareToken
        dependencies=[Depends(HTTPBearer(auto_error=False))],
        generate_unique_id_function=_id_de_operacion,
        # El primero de la lista es el de afuera: asi un 401 tambien tiene su correlation_id
        middleware=[
            Middleware(MiddlewareAccion),
            Middleware(MiddlewareToken, token=token, rutas_publicas=(RUTA_DOCS, RUTA_OPENAPI) if con_docs else ()),
        ],
    )
    app.state.contexto = contexto
    app.state.error_arranque = None
    registrar_manejadores(app)
    for publico in (version.router, sesion.router):  # se usan antes de iniciar sesion
        app.include_router(publico, prefix="/api")
    for privado in ROUTERS_CON_SESION:
        app.include_router(privado, prefix="/api", dependencies=[Depends(exigir_sesion)])
    return app


def _id_de_operacion(ruta: APIRoute) -> str:
    """El nombre de la funcion: con el se generan los nombres del cliente en TypeScript (US-237)."""
    return ruta.name
