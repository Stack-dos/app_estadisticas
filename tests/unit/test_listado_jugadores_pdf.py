"""Tests del lector del listado "Jugadores" en PDF (US-210), contra el fixture anonimizado y PDFs armados a mano."""

import shutil
from dataclasses import replace
from pathlib import Path

import pytest

from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.lectores import leer_listado
from infraestructura.ingest.listado_jugadores_pdf import leer_listado_pdf

FIXTURES = Path(__file__).parents[1] / "integration" / "fixtures"
FIXTURE = FIXTURES / "listado_jugadores_anonimo.pdf"
G = "\xad"  # el guion blando que usa Gesdeportiva en el titulo del PDF
TITULO = (f"Jugadores {G} CLUB A {G} U13{G} CORDOBA {G} ASOCIACIÓN {G} 2026 {G}", f"FEDERACION {G} 2026")
ENCABEZADO = ("Apellidos y Nombre", "Partidos jugados", "Minutos partido", "Puntos partido")
COLUMNAS_X = (20, 311, 400, 490)  # donde empieza cada columna, como en el PDF real


def pdf_con_filas(filas: list[str | tuple[str, ...]]) -> bytes:
    """
    Arma un PDF A4 de una pagina, con una fila de texto por renglon (Helvetica, WinAnsi).

    Un str va desde el margen; una tupla pone cada celda en su columna (`COLUMNAS_X`). El byte 173 se declara como
    guion blando, asi pdfplumber lo devuelve como U+00AD, igual que en el PDF real. Con esta funcion se genero el
    fixture `listado_jugadores_anonimo.pdf`: los nombres del fixture de Excel, con estadisticas inventadas y el
    mismo cambio de orden que hay entre el PDF y el Excel reales.
    """

    def texto_pdf(texto: str) -> bytes:
        return texto.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")

    flujo = bytearray()
    for renglon, fila in enumerate(filas):
        celdas = zip(COLUMNAS_X, (fila,) if isinstance(fila, str) else fila, strict=False)
        for x, celda in celdas:
            flujo += b"BT /F1 9 Tf %d %d Td (%s) Tj ET\n" % (x, 800 - 15 * renglon, texto_pdf(celda))
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(flujo), flujo),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica"
        b" /Encoding << /BaseEncoding /WinAnsiEncoding /Differences [173 /sfthyphen] >> >>",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    posiciones = []
    for numero, objeto in enumerate(objetos, 1):
        posiciones.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (numero, objeto)
    inicio_xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    pdf += b"".join(b"%010d 00000 n \n" % posicion for posicion in posiciones)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objetos) + 1, inicio_xref)
    return bytes(pdf)


def _guardar_pdf(tmp_path: Path, filas: list[str | tuple[str, ...]]) -> Path:
    ruta = tmp_path / "listado.pdf"
    ruta.write_bytes(pdf_con_filas(filas))
    return ruta


def test_el_pdf_y_el_excel_del_mismo_listado_dan_el_mismo_titulo_y_los_mismos_nombres():
    pdf = leer_listado_pdf(FIXTURE)
    excel = leer_listado(FIXTURES / "listado_jugadores_anonimo.xlsx")

    assert replace(pdf, nombres=()) == replace(excel, nombres=())
    # Gesdeportiva no ordena igual el PDF y el Excel (desempata distinto): cada uno conserva el orden de su archivo
    assert sorted(pdf.nombres) == sorted(excel.nombres)
    assert pdf.nombres != excel.nombres


def test_el_guion_blando_separa_el_titulo_aunque_falte_un_espacio(tmp_path):
    ruta = _guardar_pdf(tmp_path, ["CONFEDERACIÓN ARGENTINA DE BASQUETBOL", *TITULO, ENCABEZADO])

    listado = leer_listado_pdf(ruta)

    assert (listado.club, listado.categoria, listado.ciudad, listado.organizador, listado.anio) == (
        "CLUB A",
        "U13",
        "CORDOBA",
        "FEDERACION",
        "2026",
    )


def test_quita_las_estadisticas_y_conserva_los_nombres_sin_ellas(tmp_path):
    filas = [*TITULO, ENCABEZADO, ("PÉREZ, ANA", "25", "21,2", "3,6"), ("GÓMEZ, LUIS", "0", "0", "0"), "SOSA, EVA"]

    nombres = leer_listado_pdf(_guardar_pdf(tmp_path, filas)).nombres

    assert nombres == ("PÉREZ, ANA", "GÓMEZ, LUIS", "SOSA, EVA")


def test_un_pdf_sin_titulo_lanza_error(tmp_path):
    ruta = _guardar_pdf(tmp_path, [ENCABEZADO, ("PÉREZ, ANA", "25", "21,2", "3,6")])

    with pytest.raises(FormatoArchivoInvalidoError, match="título"):
        leer_listado_pdf(ruta)


def test_un_pdf_sin_encabezado_lanza_error(tmp_path):
    ruta = _guardar_pdf(tmp_path, [*TITULO, ("PÉREZ, ANA", "25", "21,2", "3,6")])

    with pytest.raises(FormatoArchivoInvalidoError, match="encabezado 'Apellidos y Nombre'"):
        leer_listado_pdf(ruta)


def test_un_archivo_que_no_es_pdf_lanza_error(tmp_path):
    ruta = tmp_path / "texto.pdf"
    ruta.write_text("no soy un pdf")

    with pytest.raises(FormatoArchivoInvalidoError, match=r"texto\.pdf"):
        leer_listado_pdf(ruta)


# --- leer_listado: el PDF quedo registrado ---


@pytest.mark.parametrize("nombre", ["listado.pdf", "LISTADO.PDF"])
def test_leer_listado_acepta_pdf(tmp_path, nombre):
    ruta = Path(shutil.copy(FIXTURE, tmp_path / nombre))

    assert leer_listado(ruta) == leer_listado_pdf(FIXTURE)
