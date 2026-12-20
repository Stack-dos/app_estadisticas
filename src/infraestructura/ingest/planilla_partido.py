"""Lo comun a los lectores de la planilla de partido de Gesdeportiva: el Excel (US-201) y el PDF (US-214).

En los dos formatos los valores vienen como texto; aca se convierten, asi dan exactamente el mismo resultado.
"""

import re

from dominio.exceptions import FormatoArchivoInvalidoError

# En las dos: \d es un digito, + es "uno o mas", y cada par de parentesis guarda un numero (partes[1], partes[2]).
# `mm:ss`: minutos de cualquier largo (TOTALES trae 200:00), dos puntos y segundos de 00 a 59
# ([0-5] es la decena y \d la unidad, asi 16:60 no pasa).
FORMATO_MINUTOS = re.compile(r"(\d+):([0-5]\d)")
# `convertidos/lanzados`: dos numeros separados por una barra; \s* acepta espacios alrededor de ella.
FORMATO_TIROS = re.compile(r"(\d+)\s*/\s*(\d+)")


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
