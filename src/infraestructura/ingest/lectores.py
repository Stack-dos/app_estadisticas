"""Puerta de entrada a la lectura de los archivos que exporta Gesdeportiva (Hito 2, ADR-003).

`leer_listado`: elige el lector segun la extension del archivo, asi quien lo llama (la
US-212 y la pantalla de la US-213) no sabe si el listado vino en Excel (US-206) o en PDF (US-210). Un formato
nuevo es una linea mas en `LECTORES_LISTADO`.
"""

from collections.abc import Callable
from pathlib import Path

from aplicacion.dtos.ingest_dto import ListadoJugadoresDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.listado_jugadores_excel import leer_listado_excel
from infraestructura.ingest.listado_jugadores_pdf import leer_listado_pdf

# Extension (en minusculas) -> lector. La US-213 arma con estas claves el filtro del selector de archivos.
LECTORES_LISTADO: dict[str, Callable[[Path], ListadoJugadoresDTO]] = {
    ".xlsx": leer_listado_excel,
    ".pdf": leer_listado_pdf,
}


def leer_listado(ruta: Path) -> ListadoJugadoresDTO:
    """
    Lee el listado "Jugadores" de Gesdeportiva con el lector que corresponde a la extension del archivo.

    Args:
        ruta (Path): El archivo elegido por el usuario.

    Returns:
        ListadoJugadoresDTO: El mismo resultado sea cual sea el formato.

    Raises:
        FormatoArchivoInvalidoError: Si ningun lector conoce la extension, o si el archivo no tiene el formato.
    """
    lector = LECTORES_LISTADO.get(ruta.suffix.lower())
    if lector is None:
        aceptados = ", ".join(LECTORES_LISTADO)
        raise FormatoArchivoInvalidoError(f"Formato no soportado: '{ruta.name}'. Se aceptan archivos {aceptados}.")
    return lector(ruta)
