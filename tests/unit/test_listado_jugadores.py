"""Tests de `armar_listado` (US-206): titulo y nombres del listado "Jugadores", sin importar si vino de Excel o PDF."""

import pytest

from aplicacion.dtos.ingest_dto import ListadoJugadoresDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.listado_jugadores import armar_listado

TITULO = (
    "Jugadores - UNIVERSITARIO - INFANTILES MIXTO - CORDOBA - ASOCIACIÓN - 2026 - "
    "FEDERACION DE BASQUETBOL DE LA PROVINCIA DE CORDOBA - 2026"
)


def test_separa_el_titulo_en_sus_siete_datos():
    listado = armar_listado(TITULO, ["PEREZ, JUAN"])

    assert listado == ListadoJugadoresDTO(
        club="UNIVERSITARIO",
        categoria="INFANTILES MIXTO",
        ciudad="CORDOBA",
        competencia="ASOCIACIÓN",
        temporada="2026",
        organizador="FEDERACION DE BASQUETBOL DE LA PROVINCIA DE CORDOBA",
        anio="2026",
        nombres=("PEREZ, JUAN",),
    )


def test_quita_espacios_de_mas_en_el_titulo():
    listado = armar_listado("  Jugadores -  UNIVERSITARIO  - INFANTILES   MIXTO - C - A - T - O - 2026 ", [])

    assert (listado.club, listado.categoria, listado.anio) == ("UNIVERSITARIO", "INFANTILES MIXTO", "2026")


def test_limpia_los_nombres_y_respeta_el_orden():
    nombres = ["ESPINOSA, JULIÁN ANDRÉS ", "  ACOSTA  RIVERO, TOMÁS", "NUÑEZ, MÁXIMO"]

    listado = armar_listado(TITULO, nombres)

    assert listado.nombres == ("ESPINOSA, JULIÁN ANDRÉS", "ACOSTA RIVERO, TOMÁS", "NUÑEZ, MÁXIMO")


def test_descarta_nombres_vacios():
    listado = armar_listado(TITULO, ["PEREZ, JUAN", "", "   ", "GOMEZ, ANA"])

    assert listado.nombres == ("PEREZ, JUAN", "GOMEZ, ANA")


def test_un_guion_sin_espacios_es_parte_del_nombre():
    listado = armar_listado(TITULO.replace("UNIVERSITARIO", "SAN-MARTIN"), ["ALVAREZ-LOPEZ, ANA"])

    assert listado.club == "SAN-MARTIN"
    assert listado.nombres == ("ALVAREZ-LOPEZ, ANA",)


def test_un_guion_con_espacio_de_un_solo_lado_separa_datos():
    assert armar_listado(TITULO.replace("CORDOBA - ", "CORDOBA -"), []) == armar_listado(TITULO, [])


@pytest.mark.parametrize(
    "titulo",
    [
        pytest.param(TITULO.replace(" - CORDOBA", ""), id="falta-uno"),
        pytest.param(TITULO.replace("UNIVERSITARIO", "SAN - MARTIN"), id="sobra-uno"),
        pytest.param(TITULO.replace("Jugadores", "Estadísticas"), id="otro-tipo-de-archivo"),
        pytest.param(TITULO.replace("CORDOBA", " "), id="dato-vacio"),
        pytest.param("", id="vacio"),
    ],
)
def test_un_titulo_que_no_tiene_el_formato_lanza_error(titulo):
    with pytest.raises(FormatoArchivoInvalidoError, match="título"):
        armar_listado(titulo, ["PEREZ, JUAN"])
