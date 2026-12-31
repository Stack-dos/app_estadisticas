"""Tests de integracion de la preparacion local para sincronizacion futura (US-231, ADR-012)."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime
from pathlib import Path

import pytest

import config.rutas as ruta
from dominio.entidades.club import Club
from dominio.entidades.competencia import Categoria, Competencia
from dominio.entidades.jugador import Jugador
from dominio.entidades.partido import EstadisticaEquipo, JugadorPartido, Partido, PartidoCuarto
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.persistencia.database_manager import SQLiteManager
from infraestructura.persistencia.migraciones import ID_MIGRACION_BASE, aplicar_migraciones
from infraestructura.persistencia.sync_helpers import (
    TABLAS_SINCRONIZABLES,
    guardar_estado_sync,
    leer_estado_sync,
    registrar_outbox,
)
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.repositorios.sqlite_club_repositorio import SqliteClubRepositorio
from infraestructura.repositorios.sqlite_competencia_repositorio import SqliteCompetenciaRepositorio
from infraestructura.repositorios.sqlite_jugador_repositorio import SqliteJugadorRepositorio
from infraestructura.repositorios.sqlite_partido_repositorio import SqlitePartidoRepositorio


def _crear_base_v1_0_0_con_seed(db_path: Path) -> None:
    """Construye una base real de v1.0.0 (0001 + seed, sin tablas de yoyo ni 0002)."""
    conexion = sqlite3.connect(db_path)
    try:
        conexion.execute("PRAGMA foreign_keys = ON;")
        sql_base = (Path(ruta.MIGRATIONS_DIR) / f"{ID_MIGRACION_BASE}.sql").read_text(encoding="utf-8")
        sql_seed = Path(ruta.SEED_SQL).read_text(encoding="utf-8")
        conexion.executescript(sql_base)
        conexion.executescript(sql_seed)
    finally:
        conexion.close()


def _snapshot_datos_negocio(db_path: Path) -> dict[str, list[tuple[object, ...]]]:
    """Captura todas las filas de las 8 tablas sincronizables (solo columnas de negocio v1.0.0)."""
    conexion = sqlite3.connect(db_path)
    try:
        snapshot: dict[str, list[tuple[object, ...]]] = {}
        for tabla in sorted(TABLAS_SINCRONIZABLES):
            cols = [
                str(fila[1])
                for fila in conexion.execute(f'PRAGMA table_info("{tabla}")').fetchall()
                if str(fila[1]) not in COLUMNAS_NUEVAS
            ]
            cols_sql = ", ".join(f'"{c}"' for c in cols)
            filas = conexion.execute(
                f'SELECT {cols_sql} FROM "{tabla}" ORDER BY {cols_sql}'  # noqa: S608
            ).fetchall()
            snapshot[tabla] = [tuple(fila) for fila in filas]
        return snapshot
    finally:
        conexion.close()


# Columnas que agregaron las migraciones posteriores a la v1.0.0: las de sincronizacion (0002) y las de la US-233 (0004)
COLUMNAS_NUEVAS = {"sync_id", "updated_at", "deleted_at", "dorsal", "titular", "valoracion", "masMenos"}


def _es_uuid_v4(valor: str) -> bool:
    parsed = uuid.UUID(valor)
    return parsed.version == 4 and str(parsed) == valor


def _es_utc_iso(valor: str) -> bool:
    dt = datetime.fromisoformat(valor)
    return dt.tzinfo is not None and dt.utcoffset().total_seconds() == 0  # type: ignore[union-attr]


def test_migrar_base_v1_0_0_asigna_sync_id_y_preserva_datos_e_idempotencia(tmp_path: Path) -> None:
    """AC1 y AC5: migrar desde v1.0.0 no altera datos de negocio, asigna UUID unicos y es idempotente."""
    db_path = tmp_path / "v1_0_0_real.db"
    _crear_base_v1_0_0_con_seed(db_path)
    snapshot_antes = _snapshot_datos_negocio(db_path)

    aplicadas = aplicar_migraciones(db_path, ruta.MIGRATIONS_DIR)
    assert "0002_preparacion_sync_local" in aplicadas

    # Ningun valor de negocio ni PK/FK cambio
    assert _snapshot_datos_negocio(db_path) == snapshot_antes

    conexion = sqlite3.connect(db_path)
    try:
        assert conexion.execute("PRAGMA foreign_key_check;").fetchall() == []

        sync_ids_por_tabla: dict[str, list[str]] = {}
        todos_los_sync_ids: list[str] = []
        for tabla in sorted(TABLAS_SINCRONIZABLES):
            filas = conexion.execute(
                f'SELECT sync_id, updated_at, deleted_at FROM "{tabla}"'  # noqa: S608
            ).fetchall()
            sync_ids: list[str] = []
            for sync_id, updated_at, deleted_at in filas:
                assert isinstance(sync_id, str) and _es_uuid_v4(sync_id)
                assert isinstance(updated_at, str) and _es_utc_iso(updated_at)
                assert deleted_at is None
                sync_ids.append(sync_id)
                todos_los_sync_ids.append(sync_id)
            sync_ids_por_tabla[tabla] = sorted(sync_ids)

        # Todos los sync_id generados son unicos entre si y hubo datos migrados
        assert len(todos_los_sync_ids) > 0
        assert len(set(todos_los_sync_ids)) == len(todos_los_sync_ids)

        # El backfill no genera eventos espurios en sync_outbox
        assert conexion.execute("SELECT COUNT(*) FROM sync_outbox;").fetchone()[0] == 0
    finally:
        conexion.close()

    # AC5: reabrir / volver a ejecutar migraciones no cambia identidades ni duplica eventos
    manager = SQLiteManager(str(db_path), ruta.MIGRATIONS_DIR, ruta.VISTA_SQL)
    conn_reabierta = manager.connect()
    try:
        manager.inicializar_schema()
        for tabla, ids_esperados in sync_ids_por_tabla.items():
            ids_despues = sorted(
                str(fila[0])
                for fila in conn_reabierta.execute(f'SELECT sync_id FROM "{tabla}"').fetchall()  # noqa: S608
            )
            assert ids_despues == ids_esperados
        assert conn_reabierta.execute("SELECT COUNT(*) FROM sync_outbox;").fetchone()[0] == 0
    finally:
        manager.close_connection()


def test_altas_ediciones_y_outbox_atomico_en_repositorios(db_conexion: sqlite3.Connection) -> None:
    """AC1 y AC2: cada alta y edicion genera/conserva sync_id, actualiza updated_at y registra sync_outbox."""
    club_repo = SqliteClubRepositorio(db_conexion)
    jugador_repo = SqliteJugadorRepositorio(db_conexion)
    comp_repo = SqliteCompetenciaRepositorio(db_conexion)

    club = club_repo.guardar(Club(nombre="Club Sync Test"))
    assert club is not None and club.idClub is not None
    fila_club_1 = db_conexion.execute(
        "SELECT sync_id, updated_at, deleted_at FROM club WHERE idClub = ?;", (club.idClub,)
    ).fetchone()
    assert _es_uuid_v4(fila_club_1["sync_id"])
    assert _es_utc_iso(fila_club_1["updated_at"])
    assert fila_club_1["deleted_at"] is None

    # Editar conserva el sync_id y registra nuevo evento UPSERT en outbox
    actualizado = club_repo.actualizar(Club(idClub=club.idClub, nombre="Club Sync Renombrado"))
    assert actualizado is not None
    fila_club_2 = db_conexion.execute(
        "SELECT sync_id, updated_at FROM club WHERE idClub = ?;", (club.idClub,)
    ).fetchone()
    assert fila_club_2["sync_id"] == fila_club_1["sync_id"]
    assert fila_club_2["updated_at"] >= fila_club_1["updated_at"]

    eventos_club = db_conexion.execute(
        "SELECT tabla, sync_id, operacion, enviado_en FROM sync_outbox WHERE sync_id = ? ORDER BY id;",
        (fila_club_1["sync_id"],),
    ).fetchall()
    assert [(e["tabla"], e["operacion"], e["enviado_en"]) for e in eventos_club] == [
        ("club", "UPSERT", None),
        ("club", "UPSERT", None),
    ]

    # Jugador, competencia y categoria tambien registran metadatos + outbox
    jugador = jugador_repo.guardar(Jugador(nombre="Lucas", apellido="Sync", anioNacimiento=2010))
    assert jugador is not None and jugador.idJugador is not None
    assert jugador_repo.actualizar(
        Jugador(idJugador=jugador.idJugador, nombre="Lucas", apellido="Sync Editado", anioNacimiento=2010)
    )
    comp = comp_repo.guardar_competencia(Competencia(nombre="Torneo Sync", anio=2026, tipo="Liga"))
    cat = comp_repo.guardar_categoria(Categoria(nombre="U17 Sync"))
    assert comp is not None and cat is not None

    tablas_en_outbox = {
        str(fila["tabla"]) for fila in db_conexion.execute("SELECT DISTINCT tabla FROM sync_outbox;").fetchall()
    }
    assert {"club", "jugador", "competencia", "categoria"}.issubset(tablas_en_outbox)


def test_outbox_hace_rollback_si_falla_la_transaccion(db_conexion: sqlite3.Connection) -> None:
    """AC2: si falla una transaccion, no queda ni el cambio de negocio ni su evento en sync_outbox."""
    club_repo = SqliteClubRepositorio(db_conexion)
    partido_repo = SqlitePartidoRepositorio(db_conexion)
    uow = SqliteUnidadDeTrabajo(db_conexion)  # F08: los repositorios no confirman; confirma o deshace la unidad

    outbox_antes = db_conexion.execute("SELECT COUNT(*) FROM sync_outbox;").fetchone()[0]

    # 1. Fallo por FK al crear club con usuario inexistente: rollback de club y de su evento outbox
    with pytest.raises(PersistenciaError), uow.transaccion():
        club_repo.guardar_con_entrenador(Club(nombre="Club Rollback"), id_usuario=999999, rol="DT")
    assert db_conexion.execute("SELECT COUNT(*) FROM club WHERE nombre = 'Club Rollback';").fetchone()[0] == 0
    assert db_conexion.execute("SELECT COUNT(*) FROM sync_outbox;").fetchone()[0] == outbox_antes

    # 2. Fallo en save_with_boxscore (jugador inexistente): rollback del partido y de su outbox
    partido_roto = Partido("2026-10-01", None, 1, 1, 1, 2)
    fila_rota = JugadorPartido(idJugador=999999, idPartido=0, idClub=1)
    with pytest.raises(PersistenciaError), uow.transaccion():
        partido_repo.save_with_boxscore(partido_roto, [fila_rota])
    assert db_conexion.execute("SELECT COUNT(*) FROM sync_outbox;").fetchone()[0] == outbox_antes

    # 3. Reintento valido registra correctamente el evento
    with uow.transaccion():
        club_ok = club_repo.guardar(Club(nombre="Club Reintento"))
    assert club_ok is not None
    assert db_conexion.execute("SELECT COUNT(*) FROM sync_outbox;").fetchone()[0] == outbox_antes + 1


def test_tombstones_ocultan_registros_en_repositorios_y_vistas_y_permiten_reactivar_club(
    db_conexion: sqlite3.Connection,
) -> None:
    """AC3: las bajas marcan deleted_at, registran DELETE en outbox y desaparecen de lecturas y vistas."""
    club_repo = SqliteClubRepositorio(db_conexion)
    partido_repo = SqlitePartidoRepositorio(db_conexion)

    # Crear partido con boxscore, cuartos y totales del rival
    res = partido_repo.save_with_boxscore(
        Partido("2026-10-05", "Estadio Sync", 1, 1, 1, 2),
        [JugadorPartido(idJugador=1, idPartido=0, idClub=1, minutosJugados=20.0, puntos=14, t2c=7, t2l=10)],
        cuartos=[PartidoCuarto(idClub=1, nroCuarto=1, puntos=14), PartidoCuarto(idClub=2, nroCuarto=1, puntos=10)],
        totales=[EstadisticaEquipo(idClub=2, puntos=10)],
    )
    assert res is not None
    partido_guardado, _ = res
    assert partido_guardado.idPartido is not None
    id_partido = partido_guardado.idPartido

    # Verificar que aparece en vistas antes de borrar
    assert (
        db_conexion.execute("SELECT COUNT(*) FROM v_partidos_resumen WHERE id_partido = ?;", (id_partido,)).fetchone()[
            0
        ]
        == 1
    )
    assert (
        db_conexion.execute("SELECT COUNT(*) FROM v_boxscore_completo WHERE id_partido = ?;", (id_partido,)).fetchone()[
            0
        ]
        == 1
    )

    # Eliminar partido: queda como tombstone y se oculta en repositorios y vistas
    assert partido_repo.eliminar(id_partido) is True
    assert partido_repo.buscar_por_id(id_partido) is None
    assert partido_repo.cuartos_por_partido(id_partido) == []
    assert partido_repo.boxscore_por_partido(id_partido) == []
    assert partido_repo.totales_por_partido(id_partido) == []
    assert (
        db_conexion.execute("SELECT COUNT(*) FROM v_partidos_resumen WHERE id_partido = ?;", (id_partido,)).fetchone()[
            0
        ]
        == 0
    )

    # Las filas siguen fisicamente en SQLite con deleted_at IS NOT NULL
    for tabla in ("partido", "jugadorPartido", "partidoCuarto", "estadisticaEquipoPartido"):
        eliminadas = db_conexion.execute(
            f'SELECT COUNT(*) FROM "{tabla}" WHERE idPartido = ? AND deleted_at IS NOT NULL;',  # noqa: S608
            (id_partido,),
        ).fetchone()[0]
        assert eliminadas >= 1

    # Hay eventos DELETE en sync_outbox para el partido y sus filas hijas
    borrados_outbox = {
        str(fila["tabla"])
        for fila in db_conexion.execute("SELECT DISTINCT tabla FROM sync_outbox WHERE operacion = 'DELETE';").fetchall()
    }
    assert {"partido", "jugadorPartido", "partidoCuarto", "estadisticaEquipoPartido"}.issubset(borrados_outbox)

    # Club borrado logicamente desaparece de lecturas y se puede volver a crear reactivando su sync_id
    club = club_repo.guardar(Club(nombre="Club Temporal Sync"))
    assert club is not None and club.idClub is not None
    sync_id_club = db_conexion.execute("SELECT sync_id FROM club WHERE idClub = ?;", (club.idClub,)).fetchone()[0]

    assert club_repo.eliminar(club.idClub) is True
    assert club_repo.buscar_por_id(club.idClub) is None
    assert club_repo.buscar_por_nombre("Club Temporal Sync") is None

    reactivado = club_repo.guardar(Club(nombre="Club Temporal Sync"))
    assert reactivado is not None and reactivado.idClub == club.idClub
    sync_id_reactivado = db_conexion.execute(
        "SELECT sync_id FROM club WHERE idClub = ? AND deleted_at IS NULL;", (club.idClub,)
    ).fetchone()[0]
    assert sync_id_reactivado == sync_id_club


def test_edicion_de_partido_preserva_sync_id_y_marca_tombstones_de_filas_quitadas(
    db_conexion: sqlite3.Connection,
) -> None:
    """AC1 y AC3: editar un partido conserva sync_id en filas vigentes y marca deleted_at en las quitadas."""
    partido_repo = SqlitePartidoRepositorio(db_conexion)

    creado = partido_repo.save_with_boxscore(
        Partido("2026-10-10", "Estadio A", 1, 1, 1, 2),
        [
            JugadorPartido(idJugador=1, idPartido=0, idClub=1, minutosJugados=25.0, puntos=10, t2c=5, t2l=8),
            JugadorPartido(idJugador=2, idPartido=0, idClub=1, minutosJugados=15.0, puntos=6, t2c=3, t2l=5),
        ],
        cuartos=[PartidoCuarto(idClub=1, nroCuarto=1, puntos=16)],
    )
    assert creado is not None
    partido_inicial, _ = creado
    assert partido_inicial.idPartido is not None
    id_partido = partido_inicial.idPartido

    sync_id_partido_antes = db_conexion.execute(
        "SELECT sync_id FROM partido WHERE idPartido = ?;", (id_partido,)
    ).fetchone()[0]
    sync_id_j1_antes = db_conexion.execute(
        "SELECT sync_id FROM jugadorPartido WHERE idPartido = ? AND idJugador = 1;", (id_partido,)
    ).fetchone()[0]

    # Editamos: jugador 1 cambia puntos, jugador 2 se quita, cuarto 1 se quita
    editado = partido_repo.save_with_boxscore(
        Partido("2026-10-10", "Estadio B", 1, 1, 1, 2, idPartido=id_partido),
        [JugadorPartido(idJugador=1, idPartido=id_partido, idClub=1, minutosJugados=30.0, puntos=18, t2c=9, t2l=12)],
        cuartos=[],
    )
    assert editado is not None

    # Partido y jugador 1 conservan exactamente el mismo sync_id
    assert (
        db_conexion.execute("SELECT sync_id FROM partido WHERE idPartido = ?;", (id_partido,)).fetchone()[0]
        == sync_id_partido_antes
    )
    assert (
        db_conexion.execute(
            "SELECT sync_id FROM jugadorPartido WHERE idPartido = ? AND idJugador = 1 AND deleted_at IS NULL;",
            (id_partido,),
        ).fetchone()[0]
        == sync_id_j1_antes
    )

    # Jugador 2 y cuarto 1 quedaron como tombstones
    assert (
        db_conexion.execute(
            "SELECT deleted_at FROM jugadorPartido WHERE idPartido = ? AND idJugador = 2;", (id_partido,)
        ).fetchone()[0]
        is not None
    )
    assert (
        db_conexion.execute(
            "SELECT deleted_at FROM partidoCuarto WHERE idPartido = ? AND idClub = 1 AND nroCuarto = 1;", (id_partido,)
        ).fetchone()[0]
        is not None
    )


def test_sync_estado_cursor_y_validacion_de_tabla_en_outbox(db_conexion: sqlite3.Connection) -> None:
    """AC2: sync_estado persiste cursor local de forma idempotente y registrar_outbox rechaza tablas ajenas."""
    with db_conexion:
        cursor = db_conexion.cursor()
        assert leer_estado_sync(cursor, "ultimo_pull") is None
        guardar_estado_sync(cursor, "ultimo_pull", "2026-10-10T10:00:00Z")
        assert leer_estado_sync(cursor, "ultimo_pull") == "2026-10-10T10:00:00Z"
        guardar_estado_sync(cursor, "ultimo_pull", "2026-10-11T12:00:00Z")
        assert leer_estado_sync(cursor, "ultimo_pull") == "2026-10-11T12:00:00Z"

        with pytest.raises(ValueError, match="no pertenece al agregado sincronizable"):
            registrar_outbox(cursor, "usuario", str(uuid.uuid4()), "UPSERT")
