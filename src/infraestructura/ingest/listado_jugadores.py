"""Lo comun a los lectores del listado "Jugadores" de Gesdeportiva (US-206): el Excel y el PDF (US-210).

Cada lector saca del archivo el texto del titulo y la columna de nombres; `armar_listado` los valida y los
convierte en el DTO, asi los dos formatos dan exactamente el mismo resultado.
"""

import re
from collections.abc import Iterable

from aplicacion.dtos.ingest_dto import ListadoJugadoresDTO
from dominio.exceptions import FormatoArchivoInvalidoError

INICIO_TITULO = "Jugadores"
ENCABEZADO_NOMBRES = "Apellidos y Nombre"
SEPARADOR_TITULO = " - "
FORMATO_TITULO = "Jugadores - CLUB - CATEGORÍA - CIUDAD - COMPETENCIA - TEMPORADA - ORGANIZADOR - AÑO"
PARTES_TITULO = 8  # "Jugadores" + los 7 datos
# Separa datos un guion con espacio de al menos un lado: Gesdeportiva a veces exporta `CORDOBA -ASOCIACIÓN`, y
# un guion pegado de los dos lados es parte del nombre (`MACABI-NOAR`).
SEPARADOR_FLEXIBLE = re.compile(r"\s+-\s*|\s*-\s+")

# Los dos lectores fallan con los mismos mensajes (US-210 AC3).
ERROR_SIN_TITULO = f"No se encontró el título del listado (debe empezar con '{INICIO_TITULO}')."
ERROR_SIN_ENCABEZADO = f"No se encontró el encabezado '{ENCABEZADO_NOMBRES}' debajo del título."


def limpiar(texto: str) -> str:
    """Quita los espacios de los bordes y deja uno solo entre palabras."""
    return " ".join(texto.split())


def partir_titulo(titulo: str) -> list[str]:
    """Corta el titulo en sus datos limpios: `A - B -C` -> [`A`, `B`, `C`]; `A-B` queda entero."""
    return [limpiar(parte) for parte in SEPARADOR_FLEXIBLE.split(titulo)]


def armar_listado(titulo: str, nombres: Iterable[str]) -> ListadoJugadoresDTO:
    """
    Arma el listado a partir del titulo y de los nombres tal como vienen en el archivo.

    Args:
        titulo (str): El titulo entero, p. ej. `Jugadores - UNIVERSITARIO - INFANTILES MIXTO - ... - 2026`.
        nombres (Iterable[str]): La columna `Apellidos y Nombre`, en orden. Los vacios se descartan.

    Returns:
        ListadoJugadoresDTO: Los 7 datos del titulo y los nombres limpios, en el orden del archivo.

    Raises:
        FormatoArchivoInvalidoError: Si el titulo no tiene las 8 partes, no empieza con `Jugadores` o le falta
            un dato.
    """
    partes = partir_titulo(titulo)
    if len(partes) != PARTES_TITULO or partes[0] != INICIO_TITULO or "" in partes:
        raise FormatoArchivoInvalidoError(
            f"El título del listado no tiene el formato esperado ({FORMATO_TITULO}). Se leyó: '{limpiar(titulo)}'."
        )
    _, club, categoria, ciudad, competencia, temporada, organizador, anio = partes
    return ListadoJugadoresDTO(
        club=club,
        categoria=categoria,
        ciudad=ciudad,
        competencia=competencia,
        temporada=temporada,
        organizador=organizador,
        anio=anio,
        nombres=tuple(nombre for nombre in map(limpiar, nombres) if nombre),
    )
