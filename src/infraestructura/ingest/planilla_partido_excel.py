"""Lector de la planilla de partido que exporta Gesdeportiva en Excel (US-201).

Busca cada bloque por su texto, no por su posicion (ADR-003): los dos equipos no estan en filas fijas. Lo que
significa cada celda lo resuelve `armar_fila`, que se comparte con el lector del PDF (US-214).
"""

from collections.abc import Iterable, Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

from aplicacion.dtos.ingest_dto import EquipoPlanillaDTO, PlanillaPartidoDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.excel import filas_de_excel
from infraestructura.ingest.listado_jugadores import limpiar
from infraestructura.ingest.planilla_partido import (
    ERROR_SIN_TITULO,
    FORMATOS_ENCABEZADOS,
    GRUPOS,
    armar_equipo,
    armar_planilla,
    es_inicio_titulo,
)

Fila = list[str]


def leer_planilla_excel(ruta: Path) -> PlanillaPartidoDTO:
    """
    Lee la planilla de un partido de un .xlsx de Gesdeportiva.

    Raises:
        FormatoArchivoInvalidoError: Si el archivo no se puede abrir como Excel, si le falta el titulo o el
            bloque de un equipo, o si un valor no tiene el formato esperado. El mensaje dice que fallo.
    """
    with filas_de_excel(ruta) as hoja:
        # Un solo iterador que se va consumiendo: el titulo, el primer equipo y el segundo
        filas = filas_con_texto(hoja)
        titulo = _buscar_titulo(filas)
        return armar_planilla(titulo, (leer_equipo(filas), leer_equipo(filas)))


def filas_con_texto(filas: Iterable[tuple[Any, ...]]) -> Iterator[Fila]:
    """Pasa cada celda a texto limpio (vacia = "") y saltea las filas sin ningun texto."""
    for fila in filas:
        textos = ["" if valor is None else limpiar(str(valor)) for valor in fila]
        for i, valor in enumerate(fila[:-1]):
            if isinstance(valor, datetime):
                textos[i] = _tiros_de_fecha(valor, textos[i + 1]) or textos[i]
        if any(textos):
            yield textos


def _tiros_de_fecha(fecha: datetime, porcentaje: str) -> str | None:
    """
    Recupera los tiros de una celda que Excel convirtio en fecha al editar el archivo: 3 de julio -> `3/7`.

    `3/7` puede haber quedado como dia/mes o como mes/dia: el menor son los convertidos. `7/25`, como mes/año. Decide
    el `%` de al lado, que viene redondeado. Si no confirma una sola opcion devuelve None, y la fila se rechaza.
    """
    if not porcentaje.isdecimal():
        return None
    dia_y_mes = (min(fecha.day, fecha.month), max(fecha.day, fecha.month))
    opciones = {dia_y_mes, (fecha.month, fecha.year % 100)}
    posibles = [(c, t) for c, t in opciones if 0 < c <= t and abs(100 * c / t - int(porcentaje)) < 1]
    return "{}/{}".format(*posibles[0]) if len(posibles) == 1 else None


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
    inicio, largo = _buscar_primera_columna(next(filas, []), club)
    return armar_equipo(club, (fila[inicio : inicio + largo] for fila in filas))


def _buscar_titulo(filas: Iterator[Fila]) -> str:
    """Avanza hasta la primera celda que empieza con `Estadísticas` y devuelve su texto."""
    for fila in filas:
        for texto in fila:
            if es_inicio_titulo(texto):
                return texto
    raise FormatoArchivoInvalidoError(ERROR_SIN_TITULO)


def _buscar_club(filas: Iterator[Fila]) -> str:
    """Avanza hasta la fila de grupos y devuelve el texto de la fila anterior, que es el nombre del club."""
    anterior = ""
    for fila in filas:
        textos = [texto for texto in fila if texto]
        if tuple(textos) == GRUPOS:
            return anterior
        anterior = textos[0]
    raise FormatoArchivoInvalidoError(f"No se encontró la fila de grupos de un equipo ({', '.join(GRUPOS)}).")


def _buscar_primera_columna(fila: Fila, club: str) -> tuple[int, int]:
    """
    Devuelve la posicion (desde 0) donde empiezan los encabezados y cuantos son.

    Tienen que estar todos y en orden, en alguno de los `FORMATOS_ENCABEZADOS`.
    """
    for inicio in range(len(fila)):
        for formato in FORMATOS_ENCABEZADOS:
            if tuple(fila[inicio : inicio + len(formato)]) == formato:
                return inicio, len(formato)
    raise FormatoArchivoInvalidoError(
        f"Los encabezados de '{club}' no son los esperados ({', '.join(FORMATOS_ENCABEZADOS[0])}). "
        f"Se leyó: {', '.join(texto for texto in fila if texto)}."
    )
