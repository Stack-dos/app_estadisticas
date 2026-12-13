"""Lector del listado "Jugadores" que exporta Gesdeportiva en Excel (US-206).

Busca el titulo y el encabezado por su texto, no por su posicion (ADR-003): en el archivo real el titulo esta en
A6 y el encabezado en la fila 10, pero nada garantiza que siempre sea asi. Lo que significan el titulo y los
nombres lo resuelve `armar_listado`, que comparte con el lector del PDF (US-210).
"""

import zipfile
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from openpyxl import load_workbook  # type: ignore[import-untyped]

from aplicacion.dtos.ingest_dto import ListadoJugadoresDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.listado_jugadores import armar_listado

INICIO_TITULO = "Jugadores"
ENCABEZADO_NOMBRES = "Apellidos y Nombre"

Fila = tuple[Any, ...]


def leer_listado_excel(ruta: Path) -> ListadoJugadoresDTO:
    """
    Lee el listado de jugadores de un .xlsx de Gesdeportiva.

    Args:
        ruta (Path): El archivo .xlsx.

    Returns:
        ListadoJugadoresDTO: El titulo desarmado y los nombres, en el orden del archivo.

    Raises:
        FormatoArchivoInvalidoError: Si el archivo no se puede abrir como Excel o le falta el titulo o el
            encabezado `Apellidos y Nombre`.
    """
    try:
        libro = load_workbook(ruta, read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError) as e:
        # BadZipFile: no es un zip. KeyError: es un zip, pero no tiene las partes de un .xlsx.
        raise FormatoArchivoInvalidoError(f"No se pudo abrir '{ruta.name}' como un archivo de Excel.") from e
    try:
        # Un solo iterador que se va consumiendo: primero el titulo, despues el encabezado, y lo que queda son
        # los jugadores. Asi el encabezado solo cuenta si esta debajo del titulo.
        filas: Iterator[Fila] = libro.active.iter_rows(values_only=True)
        titulo = _buscar_titulo(filas)
        columna = _buscar_columna_nombres(filas)
        nombres = (fila[columna] for fila in filas if isinstance(fila[columna], str))
        return armar_listado(titulo, nombres)
    finally:
        # En modo read_only openpyxl deja el archivo abierto hasta cerrarlo (en Windows queda bloqueado)
        libro.close()


def _buscar_titulo(filas: Iterator[Fila]) -> str:
    """Avanza hasta la primera celda que empieza con `Jugadores` y devuelve su texto."""
    for fila in filas:
        for valor in fila:
            if isinstance(valor, str) and valor.strip().startswith(INICIO_TITULO):
                return valor
    raise FormatoArchivoInvalidoError(f"No se encontró el título del listado (debe empezar con '{INICIO_TITULO}').")


def _buscar_columna_nombres(filas: Iterator[Fila]) -> int:
    """Avanza hasta la fila del encabezado y devuelve la posicion (desde 0) de la columna `Apellidos y Nombre`."""
    for fila in filas:
        for posicion, valor in enumerate(fila):
            if isinstance(valor, str) and valor.strip() == ENCABEZADO_NOMBRES:
                return posicion
    raise FormatoArchivoInvalidoError(f"No se encontró el encabezado '{ENCABEZADO_NOMBRES}' debajo del título.")
