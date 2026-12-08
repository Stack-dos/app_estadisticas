"""Tests de la copia de la base antes de migrar (US-208, ADR-008)."""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
from pathlib import Path

import pytest

import config.rutas as ruta
from infraestructura.persistencia.backup_service import borrar_copias_viejas, crear_copia
from infraestructura.persistencia.migraciones import TABLAS_BASE_V1_0_0, MigracionError, aplicar_migraciones


def _contar_filas(conexion: sqlite3.Connection) -> dict[str, int]:
    return {
        tabla: int(conexion.execute(f'SELECT COUNT(*) FROM "{tabla}"').fetchone()[0])  # noqa: S608
        for tabla in sorted(TABLAS_BASE_V1_0_0)
    }


def test_crear_copia_tiene_las_mismas_filas_y_crea_la_carpeta(db_conexion, tmp_path: Path) -> None:
    # La comilla en la carpeta prueba que la ruta va como parametro y no pegada al SQL
    destino = tmp_path / "O'Brien" / "backups" / "copia.db"

    resultado = crear_copia(db_conexion, destino)

    assert resultado == destino
    copia = sqlite3.connect(destino)
    try:
        assert _contar_filas(copia) == _contar_filas(db_conexion)
        assert sum(_contar_filas(copia).values()) > 0  # el seed cargo datos: no comparamos dos bases vacias
    finally:
        copia.close()


def test_crear_copia_no_pisa_una_copia_existente(db_conexion, tmp_path: Path) -> None:
    destino = crear_copia(db_conexion, tmp_path / "copia.db")
    antes = destino.read_bytes()

    with pytest.raises(sqlite3.Error):
        crear_copia(db_conexion, destino)

    assert destino.read_bytes() == antes


def test_crear_copia_falla_con_una_transaccion_abierta(db_conexion, tmp_path: Path) -> None:
    db_conexion.execute("UPDATE club SET nombre = nombre")  # abre una transaccion implicita
    assert db_conexion.in_transaction

    with pytest.raises(sqlite3.OperationalError):
        crear_copia(db_conexion, tmp_path / "copia.db")


def _crear_copias_falsas(carpeta: Path, cantidad: int) -> list[Path]:
    """Crea copias vacias con fechas crecientes; devuelve de la mas vieja a la mas nueva."""
    carpeta.mkdir(parents=True, exist_ok=True)
    copias = [carpeta / f"antes-de-migrar-202612{dia:02d}-120000.db" for dia in range(1, cantidad + 1)]
    for copia in copias:
        copia.touch()
    return copias


def test_la_sexta_copia_borra_la_mas_vieja(tmp_path: Path) -> None:
    """AC2: se conservan las ultimas 5 copias."""
    copias = _crear_copias_falsas(tmp_path, 6)

    borradas = borrar_copias_viejas(tmp_path)

    assert borradas == [copias[0]]
    assert sorted(tmp_path.iterdir()) == copias[1:]


def test_con_cinco_o_menos_no_borra_nada(tmp_path: Path) -> None:
    copias = _crear_copias_falsas(tmp_path, 5)

    assert borrar_copias_viejas(tmp_path) == []
    assert sorted(tmp_path.iterdir()) == copias


def test_no_toca_archivos_que_no_son_copias_antes_de_migrar(tmp_path: Path) -> None:
    _crear_copias_falsas(tmp_path, 6)
    otros = [tmp_path / "backup-manual-20200101-000000.db", tmp_path / "antes-de-migrar-notas.txt"]
    for otro in otros:
        otro.touch()

    borrar_copias_viejas(tmp_path)

    assert all(otro.exists() for otro in otros)


def test_carpeta_inexistente_no_falla(tmp_path: Path) -> None:
    assert borrar_copias_viejas(tmp_path / "no-existe") == []


def test_si_no_puede_borrar_una_copia_sigue_con_las_demas(tmp_path: Path, monkeypatch) -> None:
    copias = _crear_copias_falsas(tmp_path, 7)
    unlink_real = Path.unlink

    def unlink_que_falla_con_la_mas_vieja(self: Path, *args, **kwargs) -> None:
        if self == copias[0]:
            raise PermissionError("archivo abierto por otro programa")
        unlink_real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", unlink_que_falla_con_la_mas_vieja)

    assert borrar_copias_viejas(tmp_path) == [copias[1]]
    assert copias[0].exists()


def _sha256(archivo: Path) -> str:
    return hashlib.sha256(archivo.read_bytes()).hexdigest()


def _base_migrada_por_una_version_mas_nueva(tmp_path: Path) -> Path:
    """Base con todas las migraciones de hoy mas una ``9999_futura`` que esta version no trae."""
    carpeta_futura = tmp_path / "migrations_futuras"
    shutil.copytree(ruta.MIGRATIONS_DIR, carpeta_futura)
    (carpeta_futura / "9999_futura.sql").write_text("CREATE TABLE futura (id integer PRIMARY KEY);", encoding="utf-8")
    db_path = tmp_path / "de_una_version_nueva.db"
    aplicar_migraciones(db_path, carpeta_futura)
    return db_path


def test_base_con_migracion_desconocida_no_abre_y_no_se_modifica(tmp_path: Path) -> None:
    """AC3: una base migrada por una version mas nueva bloquea sin tocar el archivo."""
    db_path = _base_migrada_por_una_version_mas_nueva(tmp_path)
    hash_antes = _sha256(db_path)

    with pytest.raises(MigracionError, match="9999_futura"):
        aplicar_migraciones(db_path, ruta.MIGRATIONS_DIR)

    assert _sha256(db_path) == hash_antes


def test_base_al_dia_con_esta_version_abre_sin_bloquear(tmp_path: Path) -> None:
    db_path = tmp_path / "al_dia.db"
    aplicar_migraciones(db_path, ruta.MIGRATIONS_DIR)

    assert aplicar_migraciones(db_path, ruta.MIGRATIONS_DIR) == []
