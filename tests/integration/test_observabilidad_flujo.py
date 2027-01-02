"""Integracion US-110: una accion deja todos sus logs (caso de uso, repositorio) con un mismo correlation_id, y
otra accion usa otro. Base SQLite real en memoria. Los del pedido HTTP estan en `test_api_base.py`."""

from aplicacion.casos_uso.crear_club import CrearClubUseCase
from aplicacion.dtos.club_dto import CrearClubDTO
from infraestructura.observabilidad import nueva_accion
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.repositorios.sqlite_club_repositorio import SqliteClubRepositorio


def _crear(uc: CrearClubUseCase, nombre: str) -> None:
    with nueva_accion("clubes.crear"):
        uc.ejecutar(CrearClubDTO(nombre=nombre))


def test_crear_un_club_deja_todos_sus_eventos_con_el_mismo_correlation_id(db_conexion, registros_log):
    uc = CrearClubUseCase(SqliteClubRepositorio(db_conexion), unidad_de_trabajo=SqliteUnidadDeTrabajo(db_conexion))

    _crear(uc, "Club Observado")

    eventos = [(r.name, r.evento) for r in registros_log if hasattr(r, "evento")]
    assert eventos == [
        ("infraestructura.repositorios.sqlite_club_repositorio", "db_insert"),
        ("aplicacion.casos_uso.crear_club", "club_creado"),
    ]
    ids = {r.correlation_id for r in registros_log}
    assert len(ids) == 1
    assert None not in ids


def test_otra_accion_tiene_otro_correlation_id(db_conexion, registros_log):
    uc = CrearClubUseCase(SqliteClubRepositorio(db_conexion), unidad_de_trabajo=SqliteUnidadDeTrabajo(db_conexion))

    _crear(uc, "Primero")
    primera = {r.correlation_id for r in registros_log}
    registros_log.clear()
    _crear(uc, "Segundo")
    segunda = {r.correlation_id for r in registros_log}

    assert len(primera) == len(segunda) == 1
    assert primera != segunda
