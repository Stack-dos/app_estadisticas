"""F10 (#136): la migracion 0003 impide duplicados y acepta 50 minutos sin perder datos (ADR-013)."""

from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import pytest

import config.rutas as ruta
from infraestructura.persistencia.database_manager import SQLiteManager
from infraestructura.persistencia.migraciones import ID_MIGRACION_BASE, aplicar_migraciones

ID_0003 = "0003_unicos_y_tope_minutos"


def _un_partido(conexion: sqlite3.Connection) -> tuple[int, str, int, int, int, int]:
    return conexion.execute(
        "SELECT idPartido, fecha, idCompetencia, idCategoria, idClubLocal, idClubVisitante FROM partido LIMIT 1"
    ).fetchone()


def _insertar_partido(conexion: sqlite3.Connection, fecha: str, comp: int, cat: int, local: int, visit: int) -> None:
    conexion.execute(
        "INSERT INTO partido (fecha, idCompetencia, idCategoria, idClubLocal, idClubVisitante) VALUES (?, ?, ?, ?, ?)",
        (fecha, comp, cat, local, visit),
    )


@pytest.mark.parametrize("invertido", [False, True], ids=["mismo-orden", "local-y-visitante-invertidos"])
def test_partido_repetido_se_rechaza(db_conexion, invertido: bool):
    _, fecha, comp, cat, local, visit = _un_partido(db_conexion)
    if invertido:
        local, visit = visit, local

    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        _insertar_partido(db_conexion, fecha, comp, cat, local, visit)


def test_partido_borrado_no_impide_volver_a_cargarlo(db_conexion):
    id_partido, fecha, comp, cat, local, visit = _un_partido(db_conexion)
    db_conexion.execute("UPDATE partido SET deleted_at = '2026-12-20T00:00:00Z' WHERE idPartido = ?", (id_partido,))

    _insertar_partido(db_conexion, fecha, comp, cat, local, visit)


def test_inscripcion_repetida_se_rechaza(db_conexion):
    fila = db_conexion.execute("SELECT idClub, idCategoria, idCompetencia FROM inscripcion LIMIT 1").fetchone()

    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        db_conexion.execute(
            "INSERT INTO inscripcion (idClub, idCategoria, idCompetencia) VALUES (?, ?, ?)", tuple(fila)
        )


def test_jugador_con_50_minutos_se_acepta(db_conexion):
    db_conexion.execute("UPDATE jugadorPartido SET minutosJugados = 50")

    assert db_conexion.execute("SELECT MAX(minutosJugados) FROM jugadorPartido").fetchone()[0] == 50


def _base_con_datos_hasta_0002(tmp_path: Path) -> tuple[Path, Path]:
    """Base de v1.0.0 con el seed, migrada hasta la 0002 (como la de un usuario antes de esta version)."""
    carpeta = tmp_path / "migrations"
    carpeta.mkdir()
    for nombre in (f"{ID_MIGRACION_BASE}.sql", "0002_preparacion_sync_local.sql"):
        shutil.copy(Path(ruta.MIGRATIONS_DIR) / nombre, carpeta / nombre)
    db_path = tmp_path / "usuario.db"
    conexion = sqlite3.connect(db_path)
    try:
        conexion.executescript((carpeta / f"{ID_MIGRACION_BASE}.sql").read_text(encoding="utf-8"))
        conexion.executescript(Path(ruta.SEED_SQL).read_text(encoding="utf-8"))
    finally:
        conexion.close()
    aplicar_migraciones(db_path, carpeta)
    shutil.copy(Path(ruta.MIGRATIONS_DIR) / f"{ID_0003}.sql", carpeta / f"{ID_0003}.sql")
    return db_path, carpeta


def _filas_jugador_partido(db_path: Path) -> list[tuple[object, ...]]:
    conexion = sqlite3.connect(db_path)
    try:
        return conexion.execute("SELECT * FROM jugadorPartido ORDER BY idJugador, idPartido").fetchall()
    finally:
        conexion.close()


def test_migrar_una_base_con_datos_conserva_el_boxscore_y_las_vistas(tmp_path: Path):
    db_path, carpeta = _base_con_datos_hasta_0002(tmp_path)
    antes = _filas_jugador_partido(db_path)
    assert antes, "el seed tiene que traer boxscore para que el test pruebe la copia"

    assert aplicar_migraciones(db_path, carpeta) == [ID_0003]

    # Mismas filas y columnas, sync_id incluido
    assert _filas_jugador_partido(db_path) == antes
    # Con todas las migraciones: views.sql es la de hoy y lee columnas posteriores a la 0003
    manager = SQLiteManager(str(db_path), ruta.MIGRATIONS_DIR, ruta.VISTA_SQL)
    conexion = manager.connect()
    try:
        manager.inicializar_schema()
        assert conexion.execute("PRAGMA foreign_key_check").fetchall() == []
        assert conexion.execute("SELECT name FROM sqlite_master WHERE name = 'jugadorPartido_nueva'").fetchall() == []
        indices = {fila[0] for fila in conexion.execute("SELECT name FROM sqlite_master WHERE type = 'index'")}
        assert "uq_jugadorPartido_sync_id" in indices
        # Las vistas que se borraron en la 0003 vuelven y leen el boxscore copiado
        assert conexion.execute("SELECT COUNT(*) FROM v_boxscore_completo").fetchone()[0] == len(antes)
    finally:
        manager.close_connection()
