"""Lector de la planilla de partido que exporta Gesdeportiva en PDF (US-214).

pdfplumber devuelve el texto linea por linea. En el PDF real:
- los guiones vienen como guion blando (U+00AD): en el titulo, en `+/-` y en los numeros negativos;
- el titulo ocupa dos lineas y la siguiente es el club del primer equipo;
- la fila de grupos (`TC 2P`, `TC 3P`...) solo esta en el primer equipo, y falta el encabezado `Num.`;
- si hay mas de una pagina, el membrete, el titulo y los encabezados se pueden repetir en cada una (#158);
- cada jugador es una linea `14 *APELLIDOS, NOMBRES (CAP) 18:45 1 0/1 ...`: dorsal, `*` si fue titular, nombre,
  `(CAP)` si es el capitan y los 20 valores.
Lo que significa cada valor lo resuelve `armar_fila`, igual que para el Excel (US-201).
"""

import re
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path

from aplicacion.dtos.ingest_dto import EquipoPlanillaDTO, PlanillaPartidoDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.listado_jugadores import SEPARADOR_TITULO
from infraestructura.ingest.pdf import GUION_BLANDO, lineas_de_pdf
from infraestructura.ingest.planilla_partido import (
    ENCABEZADOS,
    ERROR_SIN_TITULO,
    GRUPOS,
    armar_equipo,
    armar_planilla,
    es_inicio_titulo,
)

LINEA_GRUPOS = " ".join(GRUPOS)
LINEA_ENCABEZADOS = " ".join(ENCABEZADOS[1:])  # sin `Num.`, que el PDF deja en blanco
INICIO_ENTRENADOR = "Entrenador:"
CANTIDAD_VALORES = len(ENCABEZADOS) - 2  # todos menos `Num.` y `Nombre`

# Lo que el PDF agrega alrededor del nombre, ademas del asterisco de los titulares (que lo lee `armar_fila`):
# - ^\d+\s+     : al principio (^), el dorsal y los espacios que lo separan del nombre.
# - \s*\(CAP\)$ : al final ($), `(CAP)`; las barras son para que los parentesis sean texto y no un grupo.
DORSAL = re.compile(r"^\d+\s+")
CAPITAN = re.compile(r"\s*\(CAP\)$")


def leer_planilla_pdf(ruta: Path) -> PlanillaPartidoDTO:
    """
    Lee la planilla de un partido de un .pdf de Gesdeportiva.

    Raises:
        FormatoArchivoInvalidoError: Si el archivo no se puede abrir como PDF, si le falta el titulo o el bloque
            de un equipo, o si un valor no tiene el formato esperado. El mensaje dice que fallo.
    """
    # Un solo iterador que se va consumiendo, como en el Excel: el titulo, el primer equipo y el segundo
    lineas = lineas_de_pdf(ruta)
    *membrete, inicio_titulo = _leer_hasta_titulo(lineas)
    *titulo, club = [inicio_titulo, *_leer_hasta_encabezados(lineas)]
    # Desde aca, el membrete y el titulo solo pueden ser el comienzo de otra pagina
    lineas = _sin_repetidas(lineas, [*membrete, *titulo])
    primero = _leer_equipo(club, lineas)
    club = ["", *_leer_hasta_encabezados(lineas)][-1]
    segundo = _leer_equipo(club, lineas)
    return armar_planilla(_unir_titulo(titulo), [primero, segundo])


def _leer_hasta_titulo(lineas: Iterator[str]) -> list[str]:
    """Avanza hasta la primera linea que empieza con `Estadísticas` y devuelve lo leido. La ultima es esa."""
    leidas: list[str] = []
    for linea in lineas:
        leidas.append(linea)
        if es_inicio_titulo(linea):
            return leidas
    raise FormatoArchivoInvalidoError(ERROR_SIN_TITULO)


def _leer_hasta_encabezados(lineas: Iterator[str]) -> list[str]:
    """
    Avanza hasta los encabezados, que quedan consumidos, y devuelve las lineas anteriores. La ultima es el club.

    La del entrenador y la de grupos no se incluyen.
    """
    anteriores: list[str] = []
    for linea in lineas:
        if _con_guiones(linea) == LINEA_ENCABEZADOS:
            return anteriores
        if linea != LINEA_GRUPOS and not linea.startswith(INICIO_ENTRENADOR):
            anteriores.append(linea)
    raise FormatoArchivoInvalidoError(f"No se encontraron los encabezados de un equipo ({LINEA_ENCABEZADOS}).")


def _sin_repetidas(lineas: Iterable[str], repetidas: Sequence[str]) -> Iterator[str]:
    return (linea for linea in lineas if linea not in repetidas)


def _leer_equipo(club: str, lineas: Iterator[str]) -> EquipoPlanillaDTO:
    """Lee los jugadores hasta `TOTALES`. Si el equipo sigue en otra pagina, saltea sus encabezados repetidos."""
    filas = (
        _con_guiones(linea)
        for linea in _sin_repetidas(lineas, [club, LINEA_GRUPOS])
        if not linea.startswith(INICIO_ENTRENADOR)
    )
    celdas = map(_separar_celdas, _sin_repetidas(filas, [LINEA_ENCABEZADOS]))
    return armar_equipo(_con_guiones(club), celdas, marca_titulares=True)


def _separar_celdas(linea: str) -> Sequence[str]:
    """
    Separa la linea de un jugador en celdas con el orden de `ENCABEZADOS`.

    Corta desde la derecha porque el nombre tiene una cantidad variable de palabras y los valores son siempre 20.
    Si faltara uno, una palabra del nombre caeria en `MIN` y `armar_fila` la rechaza: no se corren en silencio.
    """
    jugador, *valores = linea.rsplit(maxsplit=CANTIDAD_VALORES)
    nombre = DORSAL.sub("", jugador)
    dorsal = jugador.removesuffix(nombre)
    return [dorsal, CAPITAN.sub("", nombre), *valores]


def _unir_titulo(lineas: Sequence[str]) -> str:
    """Junta las lineas del titulo. Solo separa datos el guion seguido de un espacio: `U13- CBA` si, `A-B` no."""
    titulo = " ".join(lineas).replace(f"{GUION_BLANDO} ", SEPARADOR_TITULO)
    return _con_guiones(titulo)


def _con_guiones(texto: str) -> str:
    return texto.replace(GUION_BLANDO, "-")
