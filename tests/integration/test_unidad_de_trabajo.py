"""Unidad de trabajo simple (F08): los repositorios no confirman, confirma el caso de uso una sola vez."""

import sqlite3

import pytest

import config.rutas as ruta
from aplicacion.dtos.auth_dto import RegistrarDTO
from aplicacion.dtos.club_dto import CrearClubDTO
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.persistencia.database_manager import SQLiteManager
from infraestructura.persistencia.json_sesion_almacen import JsonSesionAlmacen
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.security.password_hasher import Pbkdf2PasswordHasher
from infraestructura.ui.flet.app import construir_dependencias


@pytest.fixture
def conexion(tmp_path):
    # En un archivo (no en memoria) para poder mirar la base desde otra conexion: ve solo lo confirmado.
    ruta = tmp_path / "base.db"
    con = sqlite3.connect(ruta)
    con.execute("CREATE TABLE t (x INTEGER UNIQUE)")
    con.commit()
    yield con
    con.close()


def _confirmados(con: sqlite3.Connection) -> list[int]:
    """Lo que ve otra conexion: solo lo que ya se confirmo."""
    ruta = con.execute("PRAGMA database_list").fetchone()[2]
    with sqlite3.connect(ruta) as otra:
        return [fila[0] for fila in otra.execute("SELECT x FROM t ORDER BY x")]


def _escribir_como_repositorio(con: sqlite3.Connection, valor: int) -> None:
    """Igual que un repositorio: escribe y no confirma."""
    con.execute("INSERT INTO t VALUES (?)", (valor,))


def test_si_termina_bien_confirma_todo_junto(conexion):
    uow = SqliteUnidadDeTrabajo(conexion)
    with uow.transaccion():
        _escribir_como_repositorio(conexion, 1)
        _escribir_como_repositorio(conexion, 2)
        assert _confirmados(conexion) == []  # adentro del bloque todavia no se confirmo nada
    assert _confirmados(conexion) == [1, 2]


def test_si_falla_en_el_medio_no_queda_nada(conexion):
    uow = SqliteUnidadDeTrabajo(conexion)
    with pytest.raises(RuntimeError), uow.transaccion():
        _escribir_como_repositorio(conexion, 1)
        raise RuntimeError("corte a mitad de la importacion")
    assert _confirmados(conexion) == []
    assert not conexion.in_transaction


def test_si_falla_la_base_no_queda_nada(conexion):
    uow = SqliteUnidadDeTrabajo(conexion)
    with pytest.raises(sqlite3.IntegrityError), uow.transaccion():
        _escribir_como_repositorio(conexion, 1)
        _escribir_como_repositorio(conexion, 1)  # UNIQUE repetido
    assert _confirmados(conexion) == []


def test_anidada_solo_confirma_la_de_afuera(conexion):
    uow = SqliteUnidadDeTrabajo(conexion)
    with uow.transaccion():
        with uow.transaccion():
            _escribir_como_repositorio(conexion, 1)
        assert _confirmados(conexion) == []  # la de adentro termino, pero no confirmo
        _escribir_como_repositorio(conexion, 2)
    assert _confirmados(conexion) == [1, 2]


def test_anidada_si_falla_la_de_afuera_se_deshace_tambien_la_de_adentro(conexion):
    uow = SqliteUnidadDeTrabajo(conexion)
    with pytest.raises(RuntimeError), uow.transaccion():
        with uow.transaccion():
            _escribir_como_repositorio(conexion, 1)
        raise RuntimeError("falla la de afuera")
    assert _confirmados(conexion) == []


def test_despues_de_un_fallo_la_siguiente_transaccion_funciona(conexion):
    uow = SqliteUnidadDeTrabajo(conexion)
    with pytest.raises(RuntimeError), uow.transaccion():
        raise RuntimeError("falla")
    with uow.transaccion():
        _escribir_como_repositorio(conexion, 3)
    assert _confirmados(conexion) == [3]


def test_si_el_commit_falla_lanza_persistencia_error_y_deshace(conexion):
    ruta = conexion.execute("PRAGMA database_list").fetchone()[2]
    bloqueo = sqlite3.connect(ruta, timeout=0)
    conexion.execute("PRAGMA busy_timeout = 0")
    uow = SqliteUnidadDeTrabajo(conexion)
    try:
        bloqueo.execute("BEGIN")
        bloqueo.execute("SELECT * FROM t").fetchall()  # otro programa leyendo: no deja confirmar
        with pytest.raises(PersistenciaError, match="No se pudieron guardar") as error, uow.transaccion():
            _escribir_como_repositorio(conexion, 1)
        assert isinstance(error.value.__cause__, sqlite3.OperationalError)
    finally:
        bloqueo.rollback()
        bloqueo.close()
    assert _confirmados(conexion) == []
    assert not conexion.in_transaction


# ------------------------------------------------------------------ con la app armada como en produccion (app.py)


@pytest.fixture
def app_en_archivo(tmp_path):
    """La app armada con `construir_dependencias` sobre una base en archivo, como cuando corre de verdad."""
    ruta_db = tmp_path / "statspro.db"
    manager = SQLiteManager(str(ruta_db), ruta.MIGRATIONS_DIR, ruta.VISTA_SQL)
    conexion = manager.connect()
    manager.inicializar_schema()
    deps = construir_dependencias(
        conexion, Pbkdf2PasswordHasher(iteraciones=1_000), JsonSesionAlmacen(tmp_path / "session.json")
    )
    yield deps, ruta_db
    conexion.close()


def _contar_desde_otra_conexion(ruta_db, sql: str) -> int:
    """Otra conexion ve solo lo confirmado: si un caso de uso no confirmo, aca no aparece."""
    with sqlite3.connect(ruta_db) as otra:
        return otra.execute(sql).fetchone()[0]


def test_lo_que_guarda_un_caso_de_uso_queda_confirmado(app_en_archivo):
    deps, ruta_db = app_en_archivo
    usuario = deps.registrar_uc.ejecutar(RegistrarDTO(nombre="Profe", email="profe@test.com", password="secreta123"))
    deps.crear_club_uc.ejecutar(CrearClubDTO(nombre="Club Confirmado"), usuario.idUsuario)

    assert _contar_desde_otra_conexion(ruta_db, "SELECT COUNT(*) FROM usuario WHERE email = 'profe@test.com'") == 1
    assert _contar_desde_otra_conexion(ruta_db, "SELECT COUNT(*) FROM club WHERE nombre = 'Club Confirmado'") == 1
    assert _contar_desde_otra_conexion(ruta_db, "SELECT COUNT(*) FROM usuarioClub") == 1


def test_si_un_caso_de_uso_falla_a_la_mitad_no_queda_nada(app_en_archivo):
    deps, ruta_db = app_en_archivo
    # El usuario 999 no existe: el club se inserta y despues falla el vinculo (clave foranea)
    with pytest.raises(PersistenciaError):
        deps.crear_club_uc.ejecutar(CrearClubDTO(nombre="Club Huerfano"), 999)

    assert _contar_desde_otra_conexion(ruta_db, "SELECT COUNT(*) FROM club WHERE nombre = 'Club Huerfano'") == 0
