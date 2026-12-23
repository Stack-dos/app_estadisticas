"""Lector del listado "Jugadores" que exporta Gesdeportiva en PDF (US-210).

pdfplumber devuelve el texto de cada pagina linea por linea. En el PDF real:
- los guiones del titulo vienen como guion blando (U+00AD) y a veces sin el espacio de antes (`MIXTO­ CORDOBA`);
- el titulo ocupa dos lineas: termina donde empieza el encabezado;
- si hay mas de una pagina, lo que esta arriba del primer jugador se puede repetir en cada una (#158);
- cada jugador es una linea `APELLIDOS, NOMBRES 25 21,2 3,6`: los tres numeros son las columnas de estadisticas.
Lo que significan el titulo y los nombres lo resuelve `armar_listado`, igual que para el Excel (US-206).
"""

import re
from collections.abc import Iterator
from pathlib import Path

from aplicacion.dtos.ingest_dto import ListadoJugadoresDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.listado_jugadores import (
    ENCABEZADO_NOMBRES,
    ERROR_SIN_ENCABEZADO,
    ERROR_SIN_TITULO,
    INICIO_TITULO,
    SEPARADOR_TITULO,
    armar_listado,
)
from infraestructura.ingest.pdf import GUION_BLANDO, lineas_de_pdf

# Partidos jugados, minutos y puntos por partido al final de la linea: "25 21,2 3,6"
ESTADISTICAS = re.compile(r"(\s+\d+(,\d+)?){3}$")


def leer_listado_pdf(ruta: Path) -> ListadoJugadoresDTO:
    """
    Lee el listado de jugadores de un .pdf de Gesdeportiva.

    Args:
        ruta (Path): El archivo .pdf.

    Returns:
        ListadoJugadoresDTO: El titulo desarmado y los nombres, en el orden del archivo.

    Raises:
        FormatoArchivoInvalidoError: Si el archivo no se puede abrir como PDF o le falta el titulo o el
            encabezado `Apellidos y Nombre`.
    """
    # Igual que en el Excel: un solo iterador, primero el titulo, despues el encabezado y el resto son jugadores
    lineas = lineas_de_pdf(ruta)
    titulo, encabezado = _leer_encabezado(lineas)
    # Los apellidos compuestos traen el guion blando: se guardan con "-", como en la planilla de partido (US-214)
    nombres = (
        ESTADISTICAS.sub("", linea).replace(GUION_BLANDO, "-") for linea in lineas if linea.strip() not in encabezado
    )
    return armar_listado(titulo, nombres)


def _leer_encabezado(lineas: Iterator[str]) -> tuple[str, set[str]]:
    """
    Consume las lineas hasta la de `Apellidos y Nombre`, incluida.

    Returns:
        tuple[str, set[str]]: El titulo en una sola linea y todas las lineas leidas (membrete, titulo y
            encabezado), para reconocerlas si otra pagina las repite.
    """
    leidas: set[str] = set()
    for linea in lineas:
        leidas.add(linea.strip())
        if linea.strip().startswith(INICIO_TITULO):
            break
    else:
        raise FormatoArchivoInvalidoError(ERROR_SIN_TITULO)
    partes = [linea]
    for linea in lineas:
        leidas.add(linea.strip())
        if linea.strip().startswith(ENCABEZADO_NOMBRES):
            # Los espacios de mas que deja el reemplazo los limpia armar_listado
            return " ".join(partes).replace(GUION_BLANDO, SEPARADOR_TITULO), leidas
        partes.append(linea)
    raise FormatoArchivoInvalidoError(ERROR_SIN_ENCABEZADO)
