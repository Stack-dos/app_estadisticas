"""Tests de la copia de la base antes de migrar (US-208, ADR-008)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from infraestructura.persistencia.backup_service import crear_copia
from infraestructura.persistencia.migraciones import TABLAS_BASE_V1_0_0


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
