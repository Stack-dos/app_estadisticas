"""Tests del lector de la planilla de partido en PDF (US-214), contra el fixture anonimizado y PDFs a mano."""

import shutil
from dataclasses import replace
from pathlib import Path

import pytest
from ayudantes_pdf import pdf_con_filas

from aplicacion.dtos.ingest_dto import EquipoPlanillaDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.lectores import leer_planilla
from infraestructura.ingest.planilla_partido import ENCABEZADOS, GRUPOS
from infraestructura.ingest.planilla_partido_pdf import leer_planilla_pdf

FIXTURES = Path(__file__).parents[1] / "integration" / "fixtures"
FIXTURE = FIXTURES / "planilla_partido_anonima.pdf"
G = "\xad"  # el guion blando que usa Gesdeportiva en el PDF

TITULO = [f"Estadísticas {G} CLUB A vs CLUB B {G} U13MX{G} CORDOBA {G}", f"ASOCIACIÓN {G} 2026 {G} CABB {G} 2026"]
LINEA_GRUPOS = " ".join(GRUPOS)
LINEA_ENCABEZADOS = " ".join(ENCABEZADOS[1:]).replace("-", G)
VALORES = f"16:30 2 1/2 50 0/0 0 0/0 0 1 0 1 0 0 3 0 0 2 0 {G}2 {G}4"
EQUIPO_A = [
    "CLUB A",
    "Entrenador:SOSA, EVA",
    LINEA_GRUPOS,
    LINEA_ENCABEZADOS,
    f"4 PEREZ, JUAN {VALORES}",
    f"TOTALES {VALORES}",
]
# Como en el PDF real: el segundo equipo no repite la fila de grupos
EQUIPO_B = ["CLUB B", "Entrenador:LUNA, LEO", LINEA_ENCABEZADOS, f"5 GOMEZ, ANA {VALORES}", f"TOTALES {VALORES}"]


def _guardar_pdf(tmp_path: Path, filas: list[str]) -> Path:
    ruta = tmp_path / "planilla.pdf"
    ruta.write_bytes(pdf_con_filas(filas))
    return ruta


def test_el_pdf_y_el_excel_del_mismo_partido_dan_la_misma_planilla():
    pdf, excel = leer_planilla_pdf(FIXTURE), leer_planilla(FIXTURES / "planilla_partido_anonima.xlsx")

    # Lo unico distinto (US-233): el PDF marca a los 5 titulares de cada equipo y el Excel no
    for equipo in (pdf.local, pdf.visitante):
        assert sum(j.titular is True for j in equipo.jugadores) == 5
    assert {j.titular for j in (*excel.local.jugadores, *excel.visitante.jugadores)} == {None}

    def sin_titulares(equipo: EquipoPlanillaDTO) -> EquipoPlanillaDTO:
        return replace(equipo, jugadores=tuple(replace(j, titular=None) for j in equipo.jugadores))

    assert replace(pdf, local=sin_titulares(pdf.local), visitante=sin_titulares(pdf.visitante)) == excel


@pytest.mark.parametrize(
    ("en_el_pdf", "nombre", "dorsal", "titular"),
    [
        ("4 PEREZ, JUAN", "PEREZ, JUAN", "4", False),
        ("00 *PEREZ, JUAN", "PEREZ, JUAN", "00", True),
        ("14 *PEREZ, JUAN (CAP)", "PEREZ, JUAN", "14", True),
        ("14 PEREZ, JUAN (CAP)", "PEREZ, JUAN", "14", False),
        ("*PEREZ, JUAN", "PEREZ, JUAN", None, True),
        (f"7 PEREZ{G}GOMEZ, JUAN DE LOS SANTOS", "PEREZ-GOMEZ, JUAN DE LOS SANTOS", "7", False),
    ],
)
def test_separa_el_dorsal_y_las_marcas_del_nombre(tmp_path, en_el_pdf, nombre, dorsal, titular):
    equipo = [linea.replace("4 PEREZ, JUAN", en_el_pdf) for linea in EQUIPO_A]

    planilla = leer_planilla_pdf(_guardar_pdf(tmp_path, [*TITULO, *equipo, *EQUIPO_B]))

    assert [(j.nombre, j.dorsal, j.titular) for j in planilla.local.jugadores] == [(nombre, dorsal, titular)]
    # Los negativos vienen con guion blando
    assert (planilla.local.jugadores[0].valoracion, planilla.local.jugadores[0].masMenos) == (-2, -4)


def test_el_guion_del_nombre_de_un_club_no_corta_el_titulo(tmp_path):
    filas = [linea.replace("CLUB A", f"UNION{G}SUR") for linea in [*TITULO, *EQUIPO_A, *EQUIPO_B]]

    planilla = leer_planilla_pdf(_guardar_pdf(tmp_path, filas))

    assert planilla.local.club == "UNION-SUR"
    assert (planilla.categoria, planilla.ciudad, planilla.organizador) == ("U13MX", "CORDOBA", "CABB")


def test_el_local_lo_dice_el_titulo_y_no_el_orden_de_los_bloques(tmp_path):
    planilla = leer_planilla_pdf(_guardar_pdf(tmp_path, [*TITULO, *EQUIPO_B, *EQUIPO_A]))

    assert (planilla.local.club, planilla.local.jugadores[0].nombre) == ("CLUB A", "PEREZ, JUAN")
    assert (planilla.visitante.club, planilla.visitante.jugadores[0].nombre) == ("CLUB B", "GOMEZ, ANA")


@pytest.mark.parametrize(
    ("filas", "mensaje"),
    [
        ([*EQUIPO_A, *EQUIPO_B], "No se encontró el título"),
        (TITULO, "encabezados de un equipo"),
        ([*TITULO, *EQUIPO_A], "encabezados de un equipo"),
        ([*TITULO, *EQUIPO_A, *EQUIPO_B[:-1]], "fila 'TOTALES' de 'CLUB B'"),
        ([*TITULO, *EQUIPO_A, *EQUIPO_B[2:]], "no son los del título"),
        ([*TITULO[:1], *EQUIPO_A, *EQUIPO_B], "título de la planilla no tiene el formato"),
        ([TITULO[0], LINEA_ENCABEZADOS, *EQUIPO_A[4:], *EQUIPO_B], "título de la planilla no tiene el formato"),
    ],
)
def test_dice_que_le_falta_a_la_planilla(tmp_path, filas, mensaje):
    with pytest.raises(FormatoArchivoInvalidoError, match=mensaje):
        leer_planilla_pdf(_guardar_pdf(tmp_path, filas))


@pytest.mark.parametrize("posicion", range(20))
def test_si_falta_un_valor_se_rechaza_en_vez_de_correr_las_columnas(tmp_path, posicion):
    valores = VALORES.split()
    del valores[posicion]
    equipo = [*EQUIPO_A[:4], f"4 PEREZ, JUAN {' '.join(valores)}", EQUIPO_A[-1]]

    with pytest.raises(FormatoArchivoInvalidoError, match="no tienen el formato"):
        leer_planilla_pdf(_guardar_pdf(tmp_path, [*TITULO, *equipo, *EQUIPO_B]))


def test_rechaza_un_archivo_que_no_es_pdf(tmp_path):
    ruta = tmp_path / "planilla.pdf"
    ruta.write_text("no soy un PDF")

    with pytest.raises(FormatoArchivoInvalidoError, match=r"No se pudo abrir 'planilla\.pdf'"):
        leer_planilla_pdf(ruta)


@pytest.mark.parametrize("nombre", ["planilla.pdf", "PLANILLA.PDF"])
def test_leer_planilla_acepta_pdf(tmp_path, nombre):
    ruta = Path(shutil.copy(FIXTURE, tmp_path / nombre))

    assert leer_planilla(ruta) == leer_planilla_pdf(FIXTURE)


# --- Planillas de mas de una pagina (F13) ---


@pytest.mark.parametrize(
    ("antes_de_la_pagina_2", "pie"),
    [
        pytest.param([], False, id="sin-repetir-nada"),
        pytest.param(TITULO, False, id="repite-el-titulo"),
        pytest.param(TITULO, True, id="con-pie-de-pagina"),
    ],
)
def test_una_planilla_con_un_equipo_por_pagina(tmp_path, antes_de_la_pagina_2, pie):
    pie_1, pie_2 = (["Página 1 de 2"], ["Página 2 de 2"]) if pie else ([], [])
    ruta = tmp_path / "planilla.pdf"
    ruta.write_bytes(pdf_con_filas([*TITULO, *EQUIPO_A, *pie_1], [*antes_de_la_pagina_2, *EQUIPO_B, *pie_2]))

    planilla = leer_planilla_pdf(ruta)

    assert (planilla.local.club, planilla.local.jugadores[0].nombre) == ("CLUB A", "PEREZ, JUAN")
    assert (planilla.visitante.club, planilla.visitante.jugadores[0].nombre) == ("CLUB B", "GOMEZ, ANA")


MEMBRETE = "CONFEDERACIÓN ARGENTINA DE BASQUETBOL"


@pytest.mark.parametrize(
    "antes_de_la_pagina_2",
    [
        pytest.param([], id="sin-repetir-nada"),
        pytest.param([LINEA_ENCABEZADOS], id="repite-encabezados"),
        pytest.param([*TITULO, LINEA_ENCABEZADOS], id="repite-titulo-y-encabezados"),
        pytest.param([MEMBRETE, *TITULO, *EQUIPO_A[:4]], id="repite-todo-lo-de-arriba"),
    ],
)
def test_un_equipo_cortado_entre_dos_paginas(tmp_path, antes_de_la_pagina_2):
    jugador_2 = f"8 SUPUESTO, BETO {VALORES}"
    *equipo_hasta_el_primer_jugador, totales = EQUIPO_A
    ruta = tmp_path / "planilla.pdf"
    ruta.write_bytes(
        pdf_con_filas(
            [MEMBRETE, *TITULO, *equipo_hasta_el_primer_jugador, "Página 1 de 2"],
            [*antes_de_la_pagina_2, jugador_2, totales, *EQUIPO_B, "Página 2 de 2"],
        )
    )

    planilla = leer_planilla_pdf(ruta)

    assert [jugador.nombre for jugador in planilla.local.jugadores] == ["PEREZ, JUAN", "SUPUESTO, BETO"]
    assert [jugador.nombre for jugador in planilla.visitante.jugadores] == ["GOMEZ, ANA"]


def test_el_segundo_equipo_cortado_entre_su_nombre_y_los_encabezados(tmp_path):
    ruta = tmp_path / "planilla.pdf"
    ruta.write_bytes(pdf_con_filas([*TITULO, *EQUIPO_A, EQUIPO_B[0]], [*TITULO, *EQUIPO_B[1:]]))

    assert leer_planilla_pdf(ruta).visitante.club == "CLUB B"
