"""Tests del lector de la planilla de partido en Excel (US-201), contra el fixture anonimizado y filas a mano."""

import shutil
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from aplicacion.dtos.ingest_dto import FilaPlanillaDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.lectores import leer_planilla
from infraestructura.ingest.planilla_partido import ENCABEZADOS, ENCABEZADOS_2024, GRUPOS
from infraestructura.ingest.planilla_partido_excel import filas_con_texto, leer_equipo, leer_planilla_excel

FIXTURE = Path(__file__).parents[1] / "integration" / "fixtures" / "planilla_partido_anonima.xlsx"
# Un Excel real de la CABB de 2024 con los nombres cambiados: titulo sin tilde, `CORDOBA -ASOCIACIÓN` y 21 columnas
FIXTURE_CABB_2024 = FIXTURE.with_name("planilla_partido_cabb_2024_anonima.xlsx")

# Todos los valores distintos, para que un mapeo cruzado entre columnas no pase desapercibido
VALORES = (
    "16:30",
    "21",
    "1/2",
    "50",
    "3/4",
    "75",
    "5/6",
    "83",
    "7",
    "8",
    "15",
    "9",
    "10",
    "11",
    "12",
    "13",
    "14",
    "16",
    "17",
    "18",
)


def _fila(nombre: str) -> tuple:
    return ("4", nombre, *VALORES)


def _bloque(*filas: tuple, club: str = "CLUB A") -> list[tuple]:
    return [(club,), GRUPOS, ENCABEZADOS, *filas]


def test_lee_los_dos_equipos_del_fixture():
    filas = filas_con_texto(load_workbook(FIXTURE).active.iter_rows(values_only=True))

    primero, segundo = leer_equipo(filas), leer_equipo(filas)

    assert (primero.club, len(primero.jugadores)) == ("CLUB LOS AROMOS", 12)
    assert (segundo.club, len(segundo.jugadores)) == ("DEPORTIVO LA RIBERA", 12)
    assert (primero.totales.puntos, segundo.totales.puntos) == (35, 58)
    assert primero.jugadores[0].nombre == "ACUÑA, BRUNO EZEQUIEL"
    assert segundo.jugadores[0].nombre == "NAVARRO, AGUSTÍN"  # en el archivo tiene un espacio al final


def test_pone_cada_columna_en_su_campo():
    equipo = leer_equipo(filas_con_texto(_bloque(_fila("PEREZ, JUAN"), _fila("TOTALES"))))

    assert equipo.jugadores == (
        FilaPlanillaDTO(
            nombre="PEREZ, JUAN",
            minutos=16.5,
            puntos=21,
            t2c=1,
            t2l=2,
            t3c=3,
            t3l=4,
            t1c=5,
            t1l=6,
            rebotesDef=7,
            rebotesOf=8,
            asistencias=9,
            recuperos=10,
            perdidas=11,
            taponesRealizados=12,
            taponesRecibidos=13,
            faltasCometidas=14,
            faltasRecibidas=16,
            dorsal="4",
            titular=None,  # el Excel no lo dice
            valoracion=17,
            masMenos=18,
        ),
    )


def test_lee_los_encabezados_de_los_excel_de_la_cabb_2024():
    filas = [("CLUB A",), GRUPOS, ENCABEZADOS_2024, _fila("PEREZ, JUAN")[:-1], _fila("TOTALES")[:-1]]

    equipo, de_2026 = leer_equipo(filas_con_texto(filas)), leer_equipo(filas_con_texto(EQUIPO_A))

    assert equipo.totales == de_2026.totales
    assert equipo.jugadores == (replace(de_2026.jugadores[0], masMenos=None),)  # ese formato no trae `+/-`


def test_encuentra_el_bloque_corrido_de_fila_y_columna():
    filas = [("TOTALES",), (None,), *[(None, None, *fila) for fila in _bloque(_fila("PEREZ, JUAN"), _fila("TOTALES"))]]
    filas.insert(-2, (None, ""))  # fila vacia entre los encabezados y el primer jugador

    equipo = leer_equipo(filas_con_texto(filas))

    assert equipo.club == "CLUB A"
    assert [jugador.nombre for jugador in equipo.jugadores] == ["PEREZ, JUAN"]


@pytest.mark.parametrize(
    ("filas", "mensaje"),
    [
        ([], "fila de grupos"),
        ([("CLUB A",), ENCABEZADOS, _fila("TOTALES")], "fila de grupos"),
        ([("CLUB A",), GRUPOS], "encabezados de 'CLUB A'"),
        ([("CLUB A",), GRUPOS, ENCABEZADOS[:-1], _fila("TOTALES")], "encabezados de 'CLUB A'"),
        (_bloque(_fila("PEREZ, JUAN")), "fila 'TOTALES' de 'CLUB A'"),
    ],
)
def test_dice_que_le_falta_al_bloque(filas, mensaje):
    with pytest.raises(FormatoArchivoInvalidoError, match=mensaje):
        leer_equipo(filas_con_texto(filas))


TITULO = ("Estadísticas - CLUB A vs CLUB B - U13MX - CORDOBA - ASOCIACIÓN - 2026 - CABB - 2026",)
EQUIPO_A = _bloque(_fila("PEREZ, JUAN"), _fila("TOTALES"))
EQUIPO_B = _bloque(_fila("GOMEZ, ANA"), _fila("TOTALES"), club="CLUB B")


def _guardar_hoja(ruta: Path, filas: list[tuple]) -> Path:
    libro = Workbook()
    for fila in filas:
        libro.active.append(fila)
    libro.save(ruta)
    return ruta


def test_lee_la_planilla_completa_del_fixture():
    planilla = leer_planilla_excel(FIXTURE)

    assert (planilla.local.club, planilla.visitante.club) == ("CLUB LOS AROMOS", "DEPORTIVO LA RIBERA")
    assert (planilla.categoria, planilla.ciudad, planilla.competencia) == ("U13MX", "CORDOBA", "ASOCIACIÓN")
    assert (planilla.temporada, planilla.organizador, planilla.anio) == ("2026", "CABB", "2026")
    assert sum(jugador.puntos for jugador in planilla.local.jugadores) == planilla.local.totales.puntos == 35
    assert sum(jugador.puntos for jugador in planilla.visitante.jugadores) == planilla.visitante.totales.puntos == 58


def test_lee_una_planilla_con_el_titulo_como_lo_exporta_la_cabb(tmp_path):
    titulo = (TITULO[0].replace("Estadísticas", "Estadisticas").replace("CORDOBA - ", "CORDOBA -"),)

    planilla = leer_planilla_excel(_guardar_hoja(tmp_path / "cabb.xlsx", [titulo, *EQUIPO_A, *EQUIPO_B]))

    assert planilla == leer_planilla_excel(_guardar_hoja(tmp_path / "normal.xlsx", [TITULO, *EQUIPO_A, *EQUIPO_B]))


def test_lee_un_excel_real_de_la_cabb_de_2024():
    planilla = leer_planilla_excel(FIXTURE_CABB_2024)

    assert (planilla.local.club, planilla.visitante.club) == ("CLUB LOS AROMOS", "DEPORTIVO LA RIBERA")
    assert (planilla.ciudad, planilla.competencia, planilla.temporada) == ("CORDOBA", "ASOCIACIÓN", "2024")
    assert (len(planilla.local.jugadores), len(planilla.visitante.jugadores)) == (10, 12)
    assert sum(jugador.puntos for jugador in planilla.local.jugadores) == planilla.local.totales.puntos == 35
    assert sum(jugador.puntos for jugador in planilla.visitante.jugadores) == planilla.visitante.totales.puntos == 111


def test_el_local_lo_dice_el_titulo_y_no_el_orden_de_los_bloques(tmp_path):
    planilla = leer_planilla_excel(_guardar_hoja(tmp_path / "invertida.xlsx", [TITULO, *EQUIPO_B, (None,), *EQUIPO_A]))

    assert (planilla.local.club, planilla.local.jugadores[0].nombre) == ("CLUB A", "PEREZ, JUAN")
    assert (planilla.visitante.club, planilla.visitante.jugadores[0].nombre) == ("CLUB B", "GOMEZ, ANA")


@pytest.mark.parametrize(
    ("filas", "mensaje"),
    [
        ([*EQUIPO_A, *EQUIPO_B], "No se encontró el título"),
        ([TITULO, *EQUIPO_A], "fila de grupos"),
        ([TITULO, *EQUIPO_A, *_bloque(_fila("TOTALES"), club="CLUB C")], "'CLUB A' y 'CLUB C'.*no son los del título"),
        ([(TITULO[0].replace("CLUB B", "CLUB A"),), *EQUIPO_A, *EQUIPO_A], "no son los del título"),
    ],
)
def test_rechaza_una_planilla_incompleta_o_que_no_coincide_con_su_titulo(tmp_path, filas, mensaje):
    with pytest.raises(FormatoArchivoInvalidoError, match=mensaje):
        leer_planilla_excel(_guardar_hoja(tmp_path / "mala.xlsx", filas))


def test_rechaza_un_archivo_que_no_es_excel(tmp_path):
    ruta = tmp_path / "planilla.xlsx"
    ruta.write_text("no soy un Excel")

    with pytest.raises(FormatoArchivoInvalidoError, match="No se pudo abrir"):
        leer_planilla_excel(ruta)


def test_cierra_el_archivo_aunque_falle(tmp_path):
    # Falla antes de la ultima fila: si las leyera todas, el archivo se cerraria solo
    ruta = _guardar_hoja(tmp_path / "mala.xlsx", [("Estadísticas - OTRO TITULO",), *EQUIPO_A, *EQUIPO_B])

    try:
        leer_planilla_excel(ruta)
        pytest.fail("tenia que fallar")
    except FormatoArchivoInvalidoError:
        # Dentro del except: el traceback todavia guarda el generador de filas, como cuando la API borra la temporal
        ruta.unlink()  # en Windows falla si quedo abierto


def _fila_con_tiros_2p(tiros: object, porcentaje: object) -> tuple:
    fila = list(_fila("PEREZ, JUAN"))
    fila[4:6] = [tiros, porcentaje]
    return tuple(fila)


@pytest.mark.parametrize(
    ("fecha", "porcentaje", "esperado"),
    [
        (datetime(2025, 7, 7), "100", (7, 7)),
        (datetime(2025, 7, 3), "43", (3, 7)),  # 3/7 leido como dia/mes
        (datetime(2025, 3, 7), 43, (3, 7)),  # 3/7 leido como mes/dia, y el % como numero
        (datetime(2025, 7, 1), "28", (7, 25)),  # 7/25 leido como mes/anio
        (datetime(1932, 10, 1), "31", (10, 32)),
    ],
)
def test_recupera_los_tiros_que_excel_convirtio_en_fecha(tmp_path, fecha, porcentaje, esperado):
    equipo = _bloque(_fila_con_tiros_2p(fecha, porcentaje), _fila("TOTALES"))

    planilla = leer_planilla_excel(_guardar_hoja(tmp_path / "fechas.xlsx", [TITULO, *equipo, *EQUIPO_B]))

    jugador = planilla.local.jugadores[0]
    assert (jugador.t2c, jugador.t2l) == esperado


@pytest.mark.parametrize("porcentaje", ["90", "", None, "x"])
def test_no_adivina_los_tiros_si_el_porcentaje_no_los_confirma(porcentaje):
    filas = _bloque(_fila_con_tiros_2p(datetime(2025, 7, 3), porcentaje), _fila("TOTALES"))

    with pytest.raises(FormatoArchivoInvalidoError, match=r"PEREZ, JUAN.*convertidos/lanzados"):
        leer_equipo(filas_con_texto(filas))


def test_leer_planilla_elige_el_lector_aunque_la_extension_este_en_mayusculas(tmp_path):
    ruta = shutil.copy(FIXTURE, tmp_path / "PLANILLA.XLSX")

    assert leer_planilla(Path(ruta)) == leer_planilla_excel(FIXTURE)


@pytest.mark.parametrize("nombre", ["planilla.xls", "planilla.txt", "planilla"])
def test_leer_planilla_rechaza_una_extension_desconocida_sin_abrir_el_archivo(nombre):
    with pytest.raises(FormatoArchivoInvalidoError, match=r"Se aceptan archivos \.xlsx"):
        leer_planilla(Path(nombre))  # no existe: si lo abriera, daria FileNotFoundError
