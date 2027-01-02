"""Apertura de los .xlsx de Gesdeportiva, comun a los lectores de Excel (US-206, US-201)."""

import zipfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from openpyxl import load_workbook  # type: ignore[import-untyped]

from dominio.exceptions import FormatoArchivoInvalidoError


@contextmanager
def filas_de_excel(ruta: Path) -> Iterator[Iterator[tuple[Any, ...]]]:
    """
    Abre un .xlsx, da las filas de su hoja activa y lo cierra al salir del `with`.

    Raises:
        FormatoArchivoInvalidoError: Si el archivo no se puede abrir como Excel.
    """
    try:
        libro = load_workbook(ruta, read_only=True, data_only=True)
    except (zipfile.BadZipFile, KeyError) as e:
        # BadZipFile: no es un zip. KeyError: es un zip, pero no tiene las partes de un .xlsx.
        raise FormatoArchivoInvalidoError(f"No se pudo abrir '{ruta.name}' como un archivo de Excel.") from e
    filas = libro.active.iter_rows(values_only=True)
    try:
        yield filas
    finally:
        # En modo read_only openpyxl deja el archivo abierto hasta cerrarlo (en Windows queda bloqueado). Las filas
        # tambien lo retienen si se dejo de leer por la mitad.
        filas.close()
        libro.close()
