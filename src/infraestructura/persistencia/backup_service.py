"""Copias de la base SQLite (US-208, ADR-008). Las reusan la US-402, la US-410 y la US-416."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from infraestructura.logger import get_logger

logger = get_logger(__name__)


def crear_copia(conexion: sqlite3.Connection, destino: str | Path) -> Path:
    """Escribe en ``destino`` una copia consistente de la base de ``conexion`` con ``VACUUM INTO``.

    Crea la carpeta de ``destino`` si no existe.

    Args:
        conexion: Conexion abierta a la base a copiar, sin una transaccion en curso.
        destino: Ruta del archivo ``.db`` nuevo; no tiene que existir.

    Returns:
        La ruta de la copia creada.

    Raises:
        sqlite3.Error: si ``destino`` ya existe y no esta vacio (``OperationalError`` si es
            una base, ``DatabaseError`` si es otro archivo), si la conexion tiene una
            transaccion abierta o si no se puede escribir el archivo.
    """
    ruta = Path(destino)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    # Parametro y no f-string: una ruta con comilla (C:\Users\O'Brien) romperia el SQL
    conexion.execute("VACUUM INTO ?", (str(ruta),))
    logger.info("Copia de la base creada", extra={"destino": str(ruta)})
    return ruta
