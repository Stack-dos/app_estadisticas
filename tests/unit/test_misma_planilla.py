"""Tests de `misma_planilla` (US-207 AC2): el Excel y el PDF de un partido son el mismo; otro partido, no."""

from dataclasses import replace
from pathlib import Path

from aplicacion.servicios.misma_planilla import misma_planilla
from infraestructura.ingest.lectores import leer_planilla

FIXTURES = Path(__file__).parent.parent / "integration" / "fixtures"
EXCEL = leer_planilla(FIXTURES / "planilla_partido_anonima.xlsx")
PDF = leer_planilla(FIXTURES / "planilla_partido_anonima.pdf")


def test_el_excel_y_el_pdf_del_mismo_partido_son_la_misma_planilla():
    assert misma_planilla(EXCEL, PDF)
    assert misma_planilla(PDF, EXCEL)


def test_mismo_titulo_con_otros_totales_no_es_la_misma_planilla():
    otros_totales = replace(
        EXCEL, visitante=replace(EXCEL.visitante, totales=replace(EXCEL.visitante.totales, puntos=1))
    )

    assert not misma_planilla(EXCEL, otros_totales)


def test_mismos_totales_con_otro_titulo_no_es_la_misma_planilla():
    assert not misma_planilla(EXCEL, replace(EXCEL, competencia="OTRA"))
    assert not misma_planilla(EXCEL, replace(EXCEL, local=replace(EXCEL.local, club="OTRO CLUB")))
