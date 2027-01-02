"""US-233: la migracion 0004 agrega los datos de la planilla sin tocar los partidos ya cargados."""

import shutil
import sqlite3
from pathlib import Path

import pytest

import config.rutas as ruta
from infraestructura.persistencia.database_manager import SQLiteManager
from infraestructura.persistencia.migraciones import aplicar_migraciones

ID_0004 = "0004_datos_de_la_planilla"
NUEVAS = ["dorsal", "titular", "valoracion", "masMenos"]


def _leer(db_path: Path, sql: str) -> list[tuple[object, ...]]:
    conexion = sqlite3.connect(db_path)
    try:
        return conexion.execute(sql).fetchall()
    finally:
        conexion.close()


def test_migrar_una_base_con_partidos_no_cambia_lo_cargado(tmp_path: Path):
    carpeta, db_path = tmp_path / "migrations", tmp_path / "usuario.db"
    shutil.copytree(ruta.MIGRATIONS_DIR, carpeta)
    (carpeta / f"{ID_0004}.sql").unlink()
    aplicar_migraciones(db_path, carpeta)
    conexion = sqlite3.connect(db_path)
    try:
        conexion.executescript(Path(ruta.SEED_SQL).read_text(encoding="utf-8"))
    finally:
        conexion.close()
    todo = "SELECT * FROM jugadorPartido ORDER BY idJugador, idPartido"
    antes = _leer(db_path, todo)
    assert antes, "el seed tiene que traer boxscore"

    assert aplicar_migraciones(db_path, Path(ruta.MIGRATIONS_DIR)) == [ID_0004]

    assert _leer(db_path, todo) == [(*fila, None, None, None, None) for fila in antes]
    assert [c[1] for c in _leer(db_path, "PRAGMA table_info(jugadorPartido)")][-4:] == NUEVAS
    manager = SQLiteManager(str(db_path), ruta.MIGRATIONS_DIR, ruta.VISTA_SQL)
    try:
        manager.connect()
        manager.inicializar_schema()
    finally:
        manager.close_connection()
    vista = _leer(db_path, "SELECT DISTINCT dorsal, titular, valoracion, mas_menos FROM v_boxscore_completo")
    assert vista == [(None, None, None, None)]


@pytest.mark.parametrize(("columna", "valor"), [("dorsal", ""), ("dorsal", "4B"), ("titular", 2)])
def test_la_base_rechaza_un_valor_invalido(db_conexion, columna, valor):
    with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
        db_conexion.execute(f"UPDATE jugadorPartido SET {columna} = ?", (valor,))  # noqa: S608


def test_la_base_acepta_negativos_y_el_00(db_conexion):
    db_conexion.execute("UPDATE jugadorPartido SET dorsal = '00', titular = 1, valoracion = -3, masMenos = -20")

    fila = db_conexion.execute("SELECT DISTINCT dorsal, titular, valoracion, masMenos FROM jugadorPartido").fetchall()
    assert [tuple(f) for f in fila] == [("00", 1, -3, -20)]
