"""Lector de la planilla de partido que exporta Gesdeportiva en Excel (US-201).

Busca cada bloque por su texto, no por su posicion (ADR-003): los dos equipos no estan en filas fijas. Lo que
significa cada celda lo resuelve `armar_fila`, que se comparte con el lector del PDF (US-214).
"""

from collections.abc import Iterable, Iterator
from typing import Any

from aplicacion.dtos.ingest_dto import EquipoPlanillaDTO, FilaPlanillaDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.listado_jugadores import limpiar
from infraestructura.ingest.planilla_partido import ENCABEZADOS, GRUPOS, NOMBRE_TOTALES, armar_fila

Fila = list[str]


def filas_con_texto(filas: Iterable[tuple[Any, ...]]) -> Iterator[Fila]:
    """Pasa cada celda a texto limpio (vacia = "") y saltea las filas sin ningun texto."""
    for fila in filas:
        textos = ["" if valor is None else limpiar(str(valor)) for valor in fila]
        if any(textos):
            yield textos


def leer_equipo(filas: Iterator[Fila]) -> EquipoPlanillaDTO:
    """
    Lee el proximo bloque de un equipo y deja el iterador justo despues de su fila `TOTALES`.

    Args:
        filas (Iterator[Fila]): Las filas que da `filas_con_texto`.

    Raises:
        FormatoArchivoInvalidoError: Si falta la fila de grupos, la de encabezados o la de `TOTALES`, o si un
            valor no se puede convertir.
    """
    club = _buscar_club(filas)
    inicio = _buscar_primera_columna(next(filas, []), club)
    jugadores: list[FilaPlanillaDTO] = []
    for fila in filas:
        datos = armar_fila(fila[inicio : inicio + len(ENCABEZADOS)])
        if datos.nombre == NOMBRE_TOTALES:
            return EquipoPlanillaDTO(club=club, jugadores=tuple(jugadores), totales=datos)
        jugadores.append(datos)
    raise FormatoArchivoInvalidoError(f"No se encontró la fila '{NOMBRE_TOTALES}' de '{club}'.")


def _buscar_club(filas: Iterator[Fila]) -> str:
    """Avanza hasta la fila de grupos y devuelve el texto de la fila anterior, que es el nombre del club."""
    anterior = ""
    for fila in filas:
        textos = [texto for texto in fila if texto]
        if tuple(textos) == GRUPOS:
            return anterior
        anterior = textos[0]
    raise FormatoArchivoInvalidoError(f"No se encontró la fila de grupos de un equipo ({', '.join(GRUPOS)}).")


def _buscar_primera_columna(fila: Fila, club: str) -> int:
    """Devuelve la posicion (desde 0) donde empiezan los `ENCABEZADOS`, que tienen que estar todos y en orden."""
    for inicio in range(len(fila)):
        if tuple(fila[inicio : inicio + len(ENCABEZADOS)]) == ENCABEZADOS:
            return inicio
    raise FormatoArchivoInvalidoError(
        f"Los encabezados de '{club}' no son los esperados ({', '.join(ENCABEZADOS)}). "
        f"Se leyó: {', '.join(texto for texto in fila if texto)}."
    )
