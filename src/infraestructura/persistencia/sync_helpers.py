"""Helpers locales para metadatos de sincronizacion y outbox transaccional (US-231, ADR-012).

Todas las funciones de escritura reciben un ``sqlite3.Cursor`` abierto por el llamador y
NUNCA ejecutan ``commit()`` por su cuenta: asi el cambio de negocio y su evento en
``sync_outbox`` se confirman o revierten en la misma transaccion SQLite.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime
from typing import Literal

OperacionSync = Literal["UPSERT", "DELETE"]

# Primer agregado sincronizable definido en ADR-012 (US-231).
TABLAS_SINCRONIZABLES: frozenset[str] = frozenset(
    {
        "club",
        "jugador",
        "competencia",
        "categoria",
        "partido",
        "partidoCuarto",
        "jugadorPartido",
        "estadisticaEquipoPartido",
    }
)


def nuevo_sync_id() -> str:
    """Genera un UUID v4 estable para identificar una fila entre dispositivos."""
    return str(uuid.uuid4())


def ahora_utc() -> str:
    """Devuelve la fecha y hora actual en formato ISO-8601 UTC ordenable (``...Z``)."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def registrar_outbox(
    cursor: sqlite3.Cursor,
    tabla: str,
    sync_id: str,
    operacion: OperacionSync,
    *,
    creado_en: str | None = None,
) -> None:
    """Registra un evento pendiente en ``sync_outbox`` dentro de la transaccion activa.

    Args:
        cursor: Cursor de la transaccion SQLite donde se escribio el cambio de negocio.
        tabla: Nombre exacto de la tabla sincronizable afectada.
        sync_id: UUID estable de la fila afectada.
        operacion: ``"UPSERT"`` (alta o modificacion) o ``"DELETE"`` (baja logica).
        creado_en: Timestamp UTC opcional; si se omite usa ``ahora_utc()``.

    Raises:
        ValueError: si ``tabla`` no pertenece al agregado sincronizable.
    """
    if tabla not in TABLAS_SINCRONIZABLES:
        raise ValueError(f"La tabla '{tabla}' no pertenece al agregado sincronizable (ADR-012)")
    timestamp = creado_en or ahora_utc()
    cursor.execute(
        """
        INSERT INTO sync_outbox (tabla, sync_id, operacion, creado_en, enviado_en)
        VALUES (?, ?, ?, ?, NULL);
        """,
        (tabla, sync_id, operacion, timestamp),
    )


def leer_estado_sync(cursor: sqlite3.Cursor, clave: str) -> str | None:
    """Lee un valor de cursor o estado local desde ``sync_estado``."""
    fila = cursor.execute("SELECT valor FROM sync_estado WHERE clave = ?;", (clave,)).fetchone()
    if fila is None:
        return None
    return str(fila[0])


def guardar_estado_sync(
    cursor: sqlite3.Cursor,
    clave: str,
    valor: str,
    *,
    actualizado_en: str | None = None,
) -> None:
    """Crea o actualiza un valor de cursor/estado local en ``sync_estado`` sin hacer commit."""
    timestamp = actualizado_en or ahora_utc()
    cursor.execute(
        """
        INSERT INTO sync_estado (clave, valor, actualizado_en)
        VALUES (?, ?, ?)
        ON CONFLICT (clave) DO UPDATE SET
            valor = excluded.valor,
            actualizado_en = excluded.actualizado_en;
        """,
        (clave, valor, timestamp),
    )
