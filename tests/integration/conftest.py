"""Fixtures de los tests de la API local (US-236): la app real con el TestClient, sin abrir ningun puerto.

La base es un archivo temporal y no `:memory:`: la API abre una conexion por pedido, y cada conexion a `:memory:` es
una base distinta. Asi tambien se prueba que una conexion ve lo que guardo la anterior.
"""

import shutil
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from ayudantes_api import TOKEN, USUARIO
from fastapi.testclient import TestClient

import config.rutas as r
from aplicacion.dtos.club_dto import CrearClubDTO
from aplicacion.servicios.session_manager import SessionManager
from infraestructura.api.app import crear_api
from infraestructura.api.contexto import ContextoApi, obtener_deps
from infraestructura.persistencia.database_manager import SQLiteManager
from infraestructura.persistencia.json_sesion_almacen import JsonSesionAlmacen
from infraestructura.security.password_hasher import Pbkdf2PasswordHasher


@pytest.fixture(scope="session")
def base_migrada(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Una base vacia con el esquema aplicado. Se migra una vez y cada test usa una copia."""
    ruta = tmp_path_factory.mktemp("api") / "base.db"
    gestor = SQLiteManager(str(ruta), r.MIGRATIONS_DIR, r.VISTA_SQL)
    gestor.connect()
    gestor.inicializar_schema()
    gestor.close_connection()
    return ruta


@pytest.fixture
def abrir_api(base_migrada: Path, tmp_path: Path) -> Iterator[Callable[[], TestClient]]:
    """Abre la API sobre la base del test. Llamarla otra vez simula cerrar y volver a abrir la app."""
    ruta_db = tmp_path / "estadisticas.db"
    shutil.copy(base_migrada, ruta_db)
    abiertos: list[TestClient] = []

    def abrir() -> TestClient:
        almacen = JsonSesionAlmacen(tmp_path / "session.json")
        contexto = ContextoApi(str(ruta_db), Pbkdf2PasswordHasher(iteraciones=1), almacen, SessionManager(almacen))
        cliente = TestClient(crear_api(contexto, TOKEN), headers={"Authorization": f"Bearer {TOKEN}"})
        cliente.__enter__()  # corre el lifespan: migra y restaura la sesion
        abiertos.append(cliente)
        return cliente

    yield abrir
    for cliente in abiertos:
        cliente.__exit__(None, None, None)


@pytest.fixture
def api(abrir_api: Callable[[], TestClient]) -> TestClient:
    """La API recien abierta, con el token puesto y sin sesion."""
    return abrir_api()


@pytest.fixture
def api_con_sesion(api: TestClient) -> TestClient:
    """La API con un entrenador registrado y logueado, todavia sin clubes."""
    assert api.post("/api/usuarios", json=USUARIO).status_code == 201
    return api


@pytest.fixture
def crear_rival(api: TestClient) -> Callable[[str], int]:
    """Crea un club rival. La API no tiene un endpoint para eso: nacen al cargar o importar un partido."""

    def crear(nombre: str) -> int:
        with contextmanager(obtener_deps)(api.app.state.contexto) as deps:
            return deps.crear_club_uc.ejecutar(CrearClubDTO(nombre)).idClub

    return crear
