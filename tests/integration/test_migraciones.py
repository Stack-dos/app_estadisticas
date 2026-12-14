"""Tests de integracion del motor de migraciones con yoyo-migrations (US-204, ADR-004)."""

from __future__ import annotations

import logging
import shutil
import sqlite3
from pathlib import Path

import pytest

import config.rutas as ruta
from infraestructura.persistencia.database_manager import SQLiteManager
from infraestructura.persistencia.migraciones import (
    ID_MIGRACION_BASE,
    TABLAS_BASE_V1_0_0,
    MigracionError,
    aplicar_migraciones,
)

FIXTURE_0002 = Path(__file__).parent / "migraciones_prueba" / "0002_agrega_columna.sql"


def _contar_filas_por_tabla(ruta_db: Path) -> dict[str, int]:
    """Devuelve {tabla: cantidad_de_filas} para todas las tablas del esquema v1.0.0."""
    conexion = sqlite3.connect(ruta_db)
    try:
        return {
            tabla: int(
                conexion.execute(f'SELECT COUNT(*) FROM "{tabla}"').fetchone()[0]  # noqa: S608
            )
            for tabla in sorted(TABLAS_BASE_V1_0_0)
        }
    finally:
        conexion.close()


def _migraciones_registradas(ruta_db: Path) -> set[str]:
    """Devuelve los IDs registrados en la tabla interna ``_yoyo_migration``."""
    conexion = sqlite3.connect(ruta_db)
    try:
        filas = conexion.execute("SELECT migration_id FROM _yoyo_migration").fetchall()
        return {str(fila[0]) for fila in filas}
    finally:
        conexion.close()


def _preparar_carpeta_migraciones(tmp_path: Path, *, incluir_0002: bool = False) -> Path:
    """Copia solo la migracion base 0001 a un directorio temporal para probar fixtures aislados sin tocar src/."""
    destino = tmp_path / "migrations"
    destino.mkdir()
    shutil.copy(Path(ruta.MIGRATIONS_DIR) / f"{ID_MIGRACION_BASE}.sql", destino / f"{ID_MIGRACION_BASE}.sql")
    if incluir_0002:
        shutil.copy(FIXTURE_0002, destino / FIXTURE_0002.name)
    return destino


def test_base_vacia_aplica_todas_las_migraciones_y_vistas(tmp_path: Path) -> None:
    """AC2: sobre una base vacia se aplican todas las migraciones y se crean las vistas."""
    db_path = tmp_path / "nueva.db"
    manager = SQLiteManager(str(db_path), ruta.MIGRATIONS_DIR, ruta.VISTA_SQL)
    conexion = manager.connect()
    try:
        manager.inicializar_schema()

        tablas = {
            str(fila[0]) for fila in conexion.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        }
        assert TABLAS_BASE_V1_0_0.issubset(tablas)
        assert "_yoyo_migration" in tablas
        assert ID_MIGRACION_BASE in _migraciones_registradas(db_path)

        # Las vistas se recrean despues de migrar y responden sin error
        assert conexion.execute("SELECT COUNT(*) FROM v_partidos_resumen").fetchone()[0] == 0
    finally:
        manager.close_connection()


def test_base_v1_0_0_con_seed_migra_sin_perder_datos(tmp_path: Path) -> None:
    """AC3: una base v1.0.0 sin tablas de yoyo marca 0001 sin ejecutarla y aplica solo 0002."""
    db_path = tmp_path / "usuario_v1_0_0.db"
    carpeta_migraciones = _preparar_carpeta_migraciones(tmp_path, incluir_0002=True)

    # Simulamos una instalacion real de v1.0.0: 0001 + seed.sql, SIN tablas de yoyo
    conexion = sqlite3.connect(db_path)
    try:
        conexion.execute("PRAGMA foreign_keys = ON;")
        sql_base = (Path(ruta.MIGRATIONS_DIR) / f"{ID_MIGRACION_BASE}.sql").read_text(encoding="utf-8")
        sql_seed = Path(ruta.SEED_SQL).read_text(encoding="utf-8")
        conexion.executescript(sql_base)
        conexion.executescript(sql_seed)
    finally:
        conexion.close()

    conteos_antes = _contar_filas_por_tabla(db_path)
    assert conteos_antes["club"] > 0

    aplicadas = aplicar_migraciones(db_path, carpeta_migraciones)

    # 0001 se marco como aplicada sin ejecutarse; solo se aplico 0002
    assert aplicadas == ["0002_agrega_columna"]
    assert _migraciones_registradas(db_path) == {ID_MIGRACION_BASE, "0002_agrega_columna"}

    # Ninguna tabla perdio ni cambio su cantidad de filas
    assert _contar_filas_por_tabla(db_path) == conteos_antes

    # La columna nueva existe y las filas viejas tienen su DEFAULT
    conexion = sqlite3.connect(db_path)
    try:
        columnas_club = {str(fila[1]) for fila in conexion.execute("PRAGMA table_info(club)").fetchall()}
        assert "nota_migracion" in columnas_club
        valores = {str(fila[0]) for fila in conexion.execute("SELECT nota_migracion FROM club").fetchall()}
        assert valores == {""}
    finally:
        conexion.close()


def test_base_al_dia_no_aplica_nada(tmp_path: Path) -> None:
    """AC4: si no hay migraciones pendientes, abrir dos veces da el mismo resultado."""
    db_path = tmp_path / "al_dia.db"
    primera = aplicar_migraciones(db_path, ruta.MIGRATIONS_DIR)
    segunda = aplicar_migraciones(db_path, ruta.MIGRATIONS_DIR)

    assert ID_MIGRACION_BASE in primera
    assert len(primera) >= 1
    assert segunda == []


def test_migracion_rota_hace_rollback_y_registra_en_log(
    tmp_path: Path,
    registros_log: list[logging.LogRecord],
) -> None:
    """AC5: una migracion que falla revierte toda su transaccion y se registra en el log."""
    db_path = tmp_path / "fallo.db"
    carpeta = _preparar_carpeta_migraciones(tmp_path)

    # Primero dejamos la base en v1.0.0
    aplicar_migraciones(db_path, carpeta)

    # Agregamos una migracion con una sentencia valida seguida de SQL invalido
    (carpeta / "0002_rota.sql").write_text(
        "CREATE TABLE tabla_que_debe_revertirse (id integer PRIMARY KEY) STRICT;\n"
        "ALTER TABLE tabla_inexistente ADD COLUMN x text;\n",
        encoding="utf-8",
    )

    with pytest.raises(MigracionError):
        aplicar_migraciones(db_path, carpeta)

    # Rollback completo: ni la primera tabla ni el registro en _yoyo_migration quedaron persistidos
    conexion = sqlite3.connect(db_path)
    try:
        tablas = {
            str(fila[0]) for fila in conexion.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        }
        assert "tabla_que_debe_revertirse" not in tablas
    finally:
        conexion.close()

    assert _migraciones_registradas(db_path) == {ID_MIGRACION_BASE}
    assert any(reg.levelno >= logging.ERROR for reg in registros_log)


def test_inicializar_schema_propaga_error_si_falla_migracion(tmp_path: Path) -> None:
    """AC5: SQLiteManager.inicializar_schema ya no sigue de largo si una migracion falla."""
    db_path = tmp_path / "manager_fallo.db"
    carpeta = _preparar_carpeta_migraciones(tmp_path)
    (carpeta / "0002_invalida.sql").write_text("SQL TOTALMENTE INVALIDO;", encoding="utf-8")

    manager = SQLiteManager(str(db_path), str(carpeta), ruta.VISTA_SQL)
    manager.connect()
    try:
        with pytest.raises(MigracionError):
            manager.inicializar_schema()
    finally:
        manager.close_connection()


def test_esquema_incompleto_sin_yoyo_no_se_asume_como_v1_0_0(tmp_path: Path) -> None:
    """ADR-004: una base con tablas parciales sin historial de yoyo se rechaza con MigracionError."""
    db_path = tmp_path / "incompleta.db"
    conexion = sqlite3.connect(db_path)
    try:
        conexion.execute("CREATE TABLE club (idCLub integer PRIMARY KEY, nombre text NOT NULL) STRICT;")
        conexion.commit()
    finally:
        conexion.close()

    with pytest.raises(MigracionError, match="incompleto"):
        aplicar_migraciones(db_path, ruta.MIGRATIONS_DIR)
