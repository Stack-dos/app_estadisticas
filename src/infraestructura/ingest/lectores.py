"""Puerta de entrada a la lectura de los archivos que exporta Gesdeportiva (Hito 2, ADR-003).

`leer_listado` y `leer_planilla` eligen el lector segun la extension del archivo, asi quien los llama no sabe si
vino en Excel o en PDF. Un formato nuevo es una linea mas en `LECTORES_LISTADO` o `LECTORES_PLANILLA`.
"""

from collections.abc import Callable, Mapping
from pathlib import Path

from aplicacion.dtos.ingest_dto import ListadoJugadoresDTO, PlanillaPartidoDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.listado_jugadores_excel import leer_listado_excel
from infraestructura.ingest.listado_jugadores_pdf import leer_listado_pdf
from infraestructura.ingest.planilla_partido_excel import leer_planilla_excel
from infraestructura.ingest.planilla_partido_pdf import leer_planilla_pdf

# Extension (en minusculas) -> lector. La US-213 arma con estas claves el filtro del selector de archivos.
LECTORES_LISTADO: dict[str, Callable[[Path], ListadoJugadoresDTO]] = {
    ".xlsx": leer_listado_excel,
    ".pdf": leer_listado_pdf,
}

LECTORES_PLANILLA: dict[str, Callable[[Path], PlanillaPartidoDTO]] = {
    ".xlsx": leer_planilla_excel,
    ".pdf": leer_planilla_pdf,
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
    return _leer(ruta, LECTORES_LISTADO)


def leer_planilla(ruta: Path) -> PlanillaPartidoDTO:
    """
    Lee la planilla de un partido de Gesdeportiva con el lector que corresponde a la extension del archivo.

    Args:
        ruta (Path): El archivo elegido por el usuario.

    Returns:
        PlanillaPartidoDTO: El mismo resultado sea cual sea el formato.

    Raises:
        FormatoArchivoInvalidoError: Si ningun lector conoce la extension, o si el archivo no tiene el formato.
    """
    return _leer(ruta, LECTORES_PLANILLA)


def _leer[T](ruta: Path, lectores: Mapping[str, Callable[[Path], T]]) -> T:
    """Lee el archivo con el lector de su extension. Si no hay ninguno, falla sin abrirlo."""
    lector = lectores.get(ruta.suffix.lower())
    if lector is None:
        aceptados = ", ".join(lectores)
        raise FormatoArchivoInvalidoError(f"Formato no soportado: '{ruta.name}'. Se aceptan archivos {aceptados}.")
    return lector(ruta)
