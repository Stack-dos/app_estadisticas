"""Copias de la base SQLite (US-208, ADR-008). Las reusan la US-402, la US-410 y la US-416."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from infraestructura.logger import get_logger

logger = get_logger(__name__)

PREFIJO_ANTES_DE_MIGRAR = "antes-de-migrar-"
COPIAS_ANTES_DE_MIGRAR_A_CONSERVAR = 5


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


def borrar_copias_viejas(
    carpeta: str | Path,
    prefijo: str = PREFIJO_ANTES_DE_MIGRAR,
    conservar: int = COPIAS_ANTES_DE_MIGRAR_A_CONSERVAR,
) -> list[Path]:
    """Deja en ``carpeta`` solo las ``conservar`` copias ``<prefijo>*.db`` mas nuevas.

    La antiguedad sale del nombre (``AAAAMMDD-HHMMSS`` ordena igual como texto que como
    fecha), no de la fecha de modificacion, que cambia si el usuario copia la carpeta.
    No borrar una copia no es grave: se registra un aviso y se sigue.

    Args:
        carpeta: Carpeta de las copias; si no existe no se hace nada.
        prefijo: Solo se tocan los archivos que empiezan asi (los backups manuales no).
        conservar: Cuantas copias quedan.

    Returns:
        Las rutas que se borraron.
    """
    copias = sorted(Path(carpeta).glob(f"{prefijo}*.db"), reverse=True)
    borradas: list[Path] = []
    for vieja in copias[conservar:]:
        try:
            vieja.unlink()
            borradas.append(vieja)
        except OSError:
            logger.warning("No se pudo borrar una copia vieja de la base", extra={"copia": str(vieja)}, exc_info=True)
    if borradas:
        logger.info("Copias viejas de la base borradas", extra={"copias": [str(b) for b in borradas]})
    return borradas
