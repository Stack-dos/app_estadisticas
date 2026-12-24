"""Tests de `validar_totales` (US-215), sobre la planilla del fixture anonimizado."""

from dataclasses import replace
from pathlib import Path

import pytest

from aplicacion.dtos.ingest_dto import EquipoPlanillaDTO, PlanillaPartidoDTO
from aplicacion.servicios.validar_totales import Diferencia, con_totales_recalculados, validar_totales
from infraestructura.ingest.lectores import leer_planilla

FIXTURE = Path(__file__).parents[1] / "integration" / "fixtures" / "planilla_partido_anonima.xlsx"


@pytest.fixture
def planilla() -> PlanillaPartidoDTO:
    return leer_planilla(FIXTURE)


def _con_totales(equipo: EquipoPlanillaDTO, **valores: float) -> EquipoPlanillaDTO:
    """El mismo equipo con algunos valores de su fila `TOTALES` cambiados."""
    return replace(equipo, totales=replace(equipo.totales, **valores))


def test_una_planilla_que_coincide_no_tiene_diferencias(planilla):
    # En el fixture, como en la planilla real, los minutos suman 199:55 y TOTALES dice 200:00
    assert validar_totales(planilla) == []


def test_dice_equipo_columna_suma_y_total(planilla):
    planilla = replace(planilla, local=_con_totales(planilla.local, puntos=36))

    assert validar_totales(planilla) == [Diferencia(equipo="CLUB LOS AROMOS", columna="puntos", suma=35, total=36)]


def test_junta_las_diferencias_de_los_dos_equipos(planilla):
    planilla = replace(
        planilla,
        local=_con_totales(planilla.local, t2c=0, faltasRecibidas=99),
        visitante=_con_totales(planilla.visitante, puntos=0),
    )

    assert [(d.equipo, d.columna) for d in validar_totales(planilla)] == [
        ("CLUB LOS AROMOS", "t2c"),
        ("CLUB LOS AROMOS", "faltasRecibidas"),
        ("DEPORTIVO LA RIBERA", "puntos"),
    ]


def test_detecta_que_falta_un_jugador(planilla):
    planilla = replace(planilla, local=replace(planilla.local, jugadores=planilla.local.jugadores[1:]))

    assert {"minutos", "puntos"} <= {d.columna for d in validar_totales(planilla)}


@pytest.mark.parametrize(("segundos", "columnas"), [(12, []), (-12, []), (13, ["minutos"]), (-13, ["minutos"])])
def test_tolera_un_segundo_de_diferencia_por_jugador(planilla, segundos, columnas):
    suma = sum(jugador.minutos for jugador in planilla.local.jugadores)  # 12 jugadores
    planilla = replace(planilla, local=_con_totales(planilla.local, minutos=suma + segundos / 60))

    assert [d.columna for d in validar_totales(planilla)] == columnas


def test_recalcular_los_totales_pone_la_suma_solo_en_lo_que_no_coincide(planilla):
    mal = replace(
        planilla,
        local=_con_totales(planilla.local, faltasCometidas=99),
        visitante=_con_totales(planilla.visitante, puntos=0),
    )

    recalculada = con_totales_recalculados(mal)

    assert validar_totales(recalculada) == []
    assert recalculada.local.totales == planilla.local.totales  # los minutos siguen en 200:00
    assert recalculada.visitante.totales.puntos == sum(j.puntos for j in planilla.visitante.jugadores)


def test_recalcular_una_planilla_que_coincide_la_deja_igual(planilla):
    assert con_totales_recalculados(planilla) == planilla
