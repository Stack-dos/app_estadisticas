"""Recibe un archivo por HTTP y se lo pasa a los lectores de `ingest` (US-236).

Los lectores piden una ruta (`Path`) porque Flet les da la del archivo elegido. Por HTTP llegan los bytes: se guardan
en una carpeta temporal mientras se leen y se borran enseguida. Ninguna planilla queda guardada (ADR-014).
"""

import tempfile
from collections.abc import Callable, Container
from pathlib import Path, PureWindowsPath

from fastapi import UploadFile

from dominio.exceptions import FormatoArchivoInvalidoError

TAMANIO_MAXIMO = 10 * 1024 * 1024  # una planilla real pesa unos 12 KB


def leer_archivo[T](archivo: UploadFile, leer: Callable[[Path], T], extensiones: Container[str]) -> T:
    """
    Lee un archivo subido con uno de los lectores de `ingest`.

    Args:
        archivo (UploadFile): Lo que mando el navegador.
        leer (Callable[[Path], T]): `leer_listado` o `leer_planilla`.
        extensiones (Container[str]): Las que ese lector acepta, en minusculas.

    Raises:
        FormatoArchivoInvalidoError: Si pesa demasiado, su extension no se acepta o no tiene el formato esperado.

    Returns:
        T: El DTO que arma el lector.
    """
    # Solo el nombre, sin carpetas: "../../x.pdf" no puede escribir afuera de la temporal. PureWindowsPath corta en
    # las dos barras, corra donde corra.
    nombre = PureWindowsPath(archivo.filename or "archivo").name
    extension = Path(nombre).suffix.lower()
    if extension not in extensiones:
        return leer(Path(nombre))  # el lector la rechaza sin abrir nada, con su mensaje de siempre
    contenido = archivo.file.read(TAMANIO_MAXIMO + 1)
    if len(contenido) > TAMANIO_MAXIMO:
        raise FormatoArchivoInvalidoError(f"'{nombre}' es demasiado grande: el máximo es 10 MB.")
    with tempfile.TemporaryDirectory(prefix="statspro-") as carpeta:
        # Nombre propio: el del usuario puede tener caracteres que el sistema no acepta
        ruta = Path(carpeta) / f"archivo{extension}"
        ruta.write_bytes(contenido)
        try:
            return leer(ruta)
        except FormatoArchivoInvalidoError as error:
            raise FormatoArchivoInvalidoError(str(error).replace(ruta.name, nombre)) from error
