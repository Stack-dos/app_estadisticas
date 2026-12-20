"""Apertura de los .pdf de Gesdeportiva, comun a los lectores de PDF (US-210, US-214)."""

from collections.abc import Iterator
from pathlib import Path

import pdfplumber
from pdfplumber.utils.exceptions import PdfminerException

from dominio.exceptions import FormatoArchivoInvalidoError

# Gesdeportiva escribe los guiones del PDF con este caracter (U+00AD), que se ve igual que "-" pero no es el mismo.
GUION_BLANDO = "\xad"


def lineas_de_pdf(ruta: Path) -> Iterator[str]:
    """
    Da las lineas de texto de todas las paginas de un .pdf, de arriba hacia abajo. El archivo ya queda cerrado.

    Raises:
        FormatoArchivoInvalidoError: Si el archivo no se puede abrir como PDF.
    """
    try:
        with pdfplumber.open(ruta) as pdf:
            texto = [pagina.extract_text() for pagina in pdf.pages]
    except PdfminerException as e:
        raise FormatoArchivoInvalidoError(f"No se pudo abrir '{ruta.name}' como un archivo PDF.") from e
    return (linea for pagina in texto for linea in pagina.splitlines())
