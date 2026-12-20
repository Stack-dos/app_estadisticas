"""Tests del lector de la planilla de partido en Excel (US-201), contra el fixture anonimizado y filas a mano."""

from pathlib import Path

import pytest
from openpyxl import load_workbook

from aplicacion.dtos.ingest_dto import FilaPlanillaDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.planilla_partido import ENCABEZADOS, GRUPOS
from infraestructura.ingest.planilla_partido_excel import filas_con_texto, leer_equipo

FIXTURE = Path(__file__).parents[1] / "integration" / "fixtures" / "planilla_partido_anonima.xlsx"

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


def _bloque(*filas: tuple) -> list[tuple]:
    return [("CLUB A",), GRUPOS, ENCABEZADOS, *filas]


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
        ),
    )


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
