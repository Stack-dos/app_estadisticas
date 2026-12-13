"""Lector del listado "Jugadores" que exporta Gesdeportiva en PDF (US-210).

pdfplumber devuelve el texto de cada pagina linea por linea. En el PDF real:
- los guiones del titulo vienen como guion blando (U+00AD) y a veces sin el espacio de antes (`MIXTO­ CORDOBA`);
- el titulo ocupa dos lineas: termina donde empieza el encabezado;
- cada jugador es una linea `APELLIDOS, NOMBRES 25 21,2 3,6`: los tres numeros son las columnas de estadisticas.
Lo que significan el titulo y los nombres lo resuelve `armar_listado`, igual que para el Excel (US-206).
"""

import re
from collections.abc import Iterator
from pathlib import Path

import pdfplumber
from pdfplumber.utils.exceptions import PdfminerException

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

GUION_BLANDO = "\xad"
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
    try:
        with pdfplumber.open(ruta) as pdf:
            texto = [pagina.extract_text() for pagina in pdf.pages]
    except PdfminerException as e:
        raise FormatoArchivoInvalidoError(f"No se pudo abrir '{ruta.name}' como un archivo PDF.") from e
    # Igual que en el Excel: un solo iterador, primero el titulo, despues el encabezado y el resto son jugadores
    lineas = (linea for pagina in texto for linea in pagina.splitlines())
    titulo = _leer_titulo(lineas)
    nombres = (ESTADISTICAS.sub("", linea) for linea in lineas)
    return armar_listado(titulo, nombres)


def _leer_titulo(lineas: Iterator[str]) -> str:
    """Junta las lineas desde la que empieza con `Jugadores` hasta el encabezado, que queda consumido."""
    for linea in lineas:
        if linea.strip().startswith(INICIO_TITULO):
            break
    else:
        raise FormatoArchivoInvalidoError(ERROR_SIN_TITULO)
    partes = [linea]
    for linea in lineas:
        if linea.strip().startswith(ENCABEZADO_NOMBRES):
            # Los espacios de mas que deja el reemplazo los limpia armar_listado
            return " ".join(partes).replace(GUION_BLANDO, SEPARADOR_TITULO)
        partes.append(linea)
    raise FormatoArchivoInvalidoError(ERROR_SIN_ENCABEZADO)
