"""Lo que comparten todos los pedidos de la API y lo que se arma de nuevo en cada uno (US-236).

- **Vive mientras la API esta prendida** (`ContextoApi`): la ruta de la base, el hasher y la sesion.
- **Se arma por pedido** (`obtener_deps`): la conexion a SQLite, los repositorios y los casos de uso. FastAPI atiende
  cada pedido en un hilo de un grupo, y dos pedidos a la vez no pueden compartir la transaccion de una conexion.
"""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

import config.rutas as r
from aplicacion.casos_uso.buscar_actualizacion import BuscarActualizacionUseCase
from aplicacion.casos_uso.omitir_version import OmitirVersionUseCase
from aplicacion.dtos.auth_dto import UsuarioDTO
from aplicacion.servicios.sesion_almacen import SesionAlmacen
from aplicacion.servicios.session_manager import SessionManager
from dominio.servicios.password_hasher import PasswordHasher
from infraestructura.api.errores import SesionRequeridaError
from infraestructura.composicion import Dependencias, armar_dependencias
from infraestructura.persistencia.database_manager import SQLiteManager


@dataclass(frozen=True)
class AvisoVersion:
    """Los dos casos de uso del aviso de version nueva."""

    buscar_uc: BuscarActualizacionUseCase
    omitir_uc: OmitirVersionUseCase


@dataclass(frozen=True)
class ContextoApi:
    """Lo que la API necesita para atender un pedido. Lo arma quien la crea: el escritorio o un test."""

    ruta_db: str
    hasher: PasswordHasher
    almacen: SesionAlmacen
    sesion: SessionManager
    aviso_version: AvisoVersion | None = None  # None: el usuario lo desactivo


def crear_gestor_db(ruta_db: str) -> SQLiteManager:
    """El gestor de la base para la API, que puede abrir la conexion en un hilo y usarla en otro."""
    return SQLiteManager(ruta_db, r.MIGRATIONS_DIR, r.VISTA_SQL, un_solo_hilo=False)


def obtener_contexto(request: Request) -> ContextoApi:
    """El contexto que `crear_api` dejo en la app."""
    contexto: ContextoApi = request.app.state.contexto
    return contexto


Contexto = Annotated[ContextoApi, Depends(obtener_contexto)]


def obtener_deps(contexto: Contexto) -> Iterator[Dependencias]:
    """Abre la conexion del pedido, arma los casos de uso y la cierra al terminar, aunque el pedido falle."""
    db = crear_gestor_db(contexto.ruta_db)
    try:
        yield armar_dependencias(db.connect(), contexto.hasher, contexto.sesion)
    finally:
        db.close_connection()


# scope="function": la conexion se cierra antes de mandar la respuesta, no despues
Deps = Annotated[Dependencias, Depends(obtener_deps, scope="function")]


def exigir_sesion(contexto: Contexto) -> UsuarioDTO:
    """El usuario logueado. Es el equivalente de la ruta protegida de la GUI (`resolver_ruta`)."""
    if not contexto.sesion.is_authenticated():
        raise SesionRequeridaError
    return contexto.sesion.usuario_actual()


UsuarioActual = Annotated[UsuarioDTO, Depends(exigir_sesion)]
