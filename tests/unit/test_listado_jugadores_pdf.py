"""Tests del lector del listado "Jugadores" en PDF (US-210), contra el fixture anonimizado y PDFs armados a mano."""

import shutil
from dataclasses import replace
from pathlib import Path

import pytest
from ayudantes_pdf import pdf_con_filas

from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.lectores import leer_listado
from infraestructura.ingest.listado_jugadores_pdf import leer_listado_pdf

FIXTURES = Path(__file__).parents[1] / "integration" / "fixtures"
FIXTURE = FIXTURES / "listado_jugadores_anonimo.pdf"
G = "\xad"  # el guion blando que usa Gesdeportiva en el titulo del PDF
TITULO = (f"Jugadores {G} CLUB A {G} U13{G} CORDOBA {G} ASOCIACIÓN {G} 2026 {G}", f"FEDERACION {G} 2026")
ENCABEZADO = ("Apellidos y Nombre", "Partidos jugados", "Minutos partido", "Puntos partido")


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


def test_el_guion_blando_de_un_apellido_compuesto_queda_como_guion(tmp_path):
    filas = [*TITULO, ENCABEZADO, (f"GARCIA{G}LOPEZ, ANA", "1", "10,0", "2,0")]

    nombres = leer_listado_pdf(_guardar_pdf(tmp_path, filas)).nombres

    assert nombres == ("GARCIA-LOPEZ, ANA",)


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


# --- Listados de mas de una pagina (F13) ---

PAGINA_1 = [("FICTICIO, ANA", "25", "21,2", "3,6"), ("SUPUESTO, BETO", "3", "4,0", "1,0")]
PAGINA_2 = [("INVENTADO, ZOILO", "1", "2,5", "0"), "IMAGINARIA, EVA"]
MEMBRETE = "CONFEDERACIÓN ARGENTINA DE BASQUETBOL"


@pytest.mark.parametrize(
    ("antes_de_la_pagina_2", "pie"),
    [
        pytest.param([], False, id="sin-repetir-nada"),
        pytest.param([ENCABEZADO], False, id="repite-encabezado"),
        pytest.param([*TITULO, ENCABEZADO], False, id="repite-titulo-y-encabezado"),
        pytest.param([MEMBRETE, *TITULO, ENCABEZADO], False, id="repite-tambien-el-membrete"),
        pytest.param([*TITULO, ENCABEZADO], True, id="con-pie-de-pagina"),
    ],
)
def test_un_listado_de_dos_paginas_junta_los_jugadores_de_las_dos(tmp_path, antes_de_la_pagina_2, pie):
    pie_1, pie_2 = (["Página 1 de 2"], ["Página 2 de 2"]) if pie else ([], [])
    ruta = tmp_path / "listado.pdf"
    ruta.write_bytes(
        pdf_con_filas(
            [MEMBRETE, *TITULO, ENCABEZADO, *PAGINA_1, *pie_1],
            [*antes_de_la_pagina_2, *PAGINA_2, *pie_2],
        )
    )

    listado = leer_listado_pdf(ruta)

    assert listado.nombres == ("FICTICIO, ANA", "SUPUESTO, BETO", "INVENTADO, ZOILO", "IMAGINARIA, EVA")
    assert (listado.club, listado.categoria) == ("CLUB A", "U13")


def test_un_jugador_repetido_en_otra_pagina_no_se_descarta(tmp_path):
    """Solo se ignora lo que esta arriba del primer jugador: dos homonimos los resuelve el entrenador (F07)."""
    ruta = tmp_path / "listado.pdf"
    ruta.write_bytes(pdf_con_filas([*TITULO, ENCABEZADO, "FICTICIO, ANA"], [ENCABEZADO, "FICTICIO, ANA"]))

    assert leer_listado_pdf(ruta).nombres == ("FICTICIO, ANA", "FICTICIO, ANA")
