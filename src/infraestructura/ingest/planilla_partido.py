"""Lo comun a los lectores de la planilla de partido de Gesdeportiva: el Excel (US-201) y el PDF (US-214).

En los dos formatos los valores vienen como texto; aca se convierten, asi dan exactamente el mismo resultado.
"""

import re
from typing import NamedTuple

from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.listado_jugadores import PARTES_TITULO, SEPARADOR_TITULO, limpiar

INICIO_TITULO = "Estadísticas"
SEPARADOR_CLUBES = " vs "
FORMATO_TITULO = "Estadísticas - LOCAL vs VISITANTE - CATEGORÍA - CIUDAD - COMPETENCIA - TEMPORADA - ORGANIZADOR - AÑO"

# En las dos: \d es un digito, + es "uno o mas", y cada par de parentesis guarda un numero (partes[1], partes[2]).
# `mm:ss`: minutos de cualquier largo (TOTALES trae 200:00), dos puntos y segundos de 00 a 59
# ([0-5] es la decena y \d la unidad, asi 16:60 no pasa).
FORMATO_MINUTOS = re.compile(r"(\d+):([0-5]\d)")
# `convertidos/lanzados`: dos numeros separados por una barra; \s* acepta espacios alrededor de ella.
FORMATO_TIROS = re.compile(r"(\d+)\s*/\s*(\d+)")


class TituloPlanilla(NamedTuple):
    """Los 8 datos del titulo de la planilla, tal cual el archivo los nombra."""

    local: str
    visitante: str
    categoria: str
    ciudad: str
    competencia: str
    temporada: str
    organizador: str
    anio: str


def separar_titulo(titulo: str) -> TituloPlanilla:
    """
    Separa el titulo de la planilla en sus datos.

    Raises:
        FormatoArchivoInvalidoError: Si el titulo no tiene las 8 partes, no empieza con `Estadísticas`, le falta
            un dato o no nombra a dos clubes separados por ` vs `.
    """
    partes = [limpiar(parte) for parte in titulo.split(SEPARADOR_TITULO)]
    if len(partes) == PARTES_TITULO and partes[0] == INICIO_TITULO and "" not in partes:
        clubes = partes[1].split(SEPARADOR_CLUBES)
        if len(clubes) == 2:
            return TituloPlanilla(*clubes, *partes[2:])
    raise FormatoArchivoInvalidoError(
        f"El título de la planilla no tiene el formato esperado ({FORMATO_TITULO}). Se leyó: '{limpiar(titulo)}'."
    )


def convertir_minutos(texto: str) -> float:
    """
    Convierte `mm:ss` en minutos con decimales, sin redondear: `16:30` -> 16.5.

    Raises:
        FormatoArchivoInvalidoError: Si el texto no tiene el formato `mm:ss`.
    """
    partes = FORMATO_MINUTOS.fullmatch(texto.strip())
    if partes is None:
        raise FormatoArchivoInvalidoError(f"Los minutos '{texto}' no tienen el formato mm:ss.")
    return int(partes[1]) + int(partes[2]) / 60


def convertir_tiros(texto: str) -> tuple[int, int]:
    """
    Convierte una celda `A/I` en (convertidos, lanzados): `1/8` -> (1, 8).

    Raises:
        FormatoArchivoInvalidoError: Si el texto no tiene el formato `convertidos/lanzados`.
    """
    partes = FORMATO_TIROS.fullmatch(texto.strip())
    if partes is None:
        raise FormatoArchivoInvalidoError(f"Los tiros '{texto}' no tienen el formato convertidos/lanzados.")
    return int(partes[1]), int(partes[2])
