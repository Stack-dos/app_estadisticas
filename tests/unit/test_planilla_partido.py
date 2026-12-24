"""Tests de lo comun a los lectores de la planilla de partido (US-201)."""

import pytest

from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.planilla_partido import (
    armar_fila,
    convertir_entero,
    convertir_minutos,
    convertir_tiros,
    separar_titulo,
)

TITULO = "Estadísticas - CLUB A vs CLUB B - U13MX - CORDOBA - ASOCIACIÓN - 2026 - CABB - 2025"


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("16:30", 16.5), ("20:00", 20.0), ("0:00", 0.0), ("00:45", 0.75), ("200:00", 200.0), (" 16:30 ", 16.5)],
)
def test_convierte_minutos(texto, esperado):
    assert convertir_minutos(texto) == esperado


def test_los_minutos_no_se_redondean():
    assert convertir_minutos("13:29") == pytest.approx(13.483333, abs=1e-6)


@pytest.mark.parametrize("texto", ["", "16", "16:3", "16:60", "16:30:00", "-1:30", "16.5", "ab:cd"])
def test_rechaza_minutos_con_otro_formato(texto):
    with pytest.raises(FormatoArchivoInvalidoError, match="mm:ss"):
        convertir_minutos(texto)


@pytest.mark.parametrize(
    ("texto", "esperado"), [("1/8", (1, 8)), ("0/0", (0, 0)), ("24/61", (24, 61)), (" 1 / 8 ", (1, 8))]
)
def test_convierte_tiros(texto, esperado):
    assert convertir_tiros(texto) == esperado


@pytest.mark.parametrize("texto", ["", "5", "1/", "/8", "1/8/2", "-1/8", "1-8", "a/b"])
def test_rechaza_tiros_con_otro_formato(texto):
    with pytest.raises(FormatoArchivoInvalidoError, match="convertidos/lanzados"):
        convertir_tiros(texto)


def test_separa_el_titulo():
    titulo = separar_titulo(TITULO)

    assert (titulo.local, titulo.visitante) == ("CLUB A", "CLUB B")
    assert (titulo.categoria, titulo.ciudad, titulo.competencia) == ("U13MX", "CORDOBA", "ASOCIACIÓN")
    assert (titulo.temporada, titulo.organizador, titulo.anio) == ("2026", "CABB", "2025")


def test_limpia_los_espacios_de_mas_del_titulo():
    assert separar_titulo("  " + TITULO.replace(" vs ", "  vs   ").replace("U13MX", " U13MX ")) == separar_titulo(
        TITULO
    )


@pytest.mark.parametrize(
    "titulo",
    [
        pytest.param(TITULO.replace("Estadísticas", "Estadisticas"), id="sin-tilde"),
        pytest.param(TITULO.replace("Estadísticas", "ESTADISTICAS"), id="mayusculas"),
        pytest.param(TITULO.replace("CORDOBA - ", "CORDOBA -"), id="sin-espacio-despues-del-guion"),
        pytest.param(TITULO.replace(" - ASOCIACIÓN", "- ASOCIACIÓN"), id="sin-espacio-antes-del-guion"),
    ],
)
def test_acepta_las_variantes_de_titulo_de_los_excel_de_la_cabb(titulo):
    assert separar_titulo(titulo) == separar_titulo(TITULO)


def test_un_guion_pegado_de_los_dos_lados_es_parte_del_dato():
    titulo = separar_titulo(TITULO.replace("CLUB A", "MACABI-NOAR"))

    assert titulo.local == "MACABI-NOAR"


@pytest.mark.parametrize(
    "titulo",
    [
        "",
        TITULO.replace("Estadísticas", "Jugadores"),
        TITULO.removesuffix(" - 2025"),
        TITULO + " - OTRO",
        TITULO.replace("U13MX", " "),
        TITULO.replace(" vs ", " "),
        TITULO.replace("CLUB A vs", "vs"),
        TITULO.replace("vs CLUB B", "vs"),
        TITULO.replace("CLUB B", "CLUB B vs CLUB C"),
    ],
)
def test_rechaza_un_titulo_con_otro_formato(titulo):
    with pytest.raises(FormatoArchivoInvalidoError, match="título de la planilla"):
        separar_titulo(titulo)


@pytest.mark.parametrize("texto", ["", "-1", "1.5", "1/8", "abc"])
def test_rechaza_un_entero_con_otro_formato(texto):
    with pytest.raises(FormatoArchivoInvalidoError, match="número entero"):
        convertir_entero(texto)


def test_el_error_de_una_fila_dice_de_quien_es():
    celdas = ["4", "PEREZ, JUAN ", "", "2", "1/1", "100", "0/0", "0", "0/0", "0", *["0"] * 12]

    with pytest.raises(FormatoArchivoInvalidoError, match=r"PEREZ, JUAN.*mm:ss"):
        armar_fila(celdas)


def test_una_fila_de_21_columnas_da_lo_mismo_que_una_de_22():
    celdas = ["4", "PEREZ, JUAN", "16:30", "2", "1/1", "100", "0/0", "0", "0/0", "0", *map(str, range(10)), "5", "+3"]

    assert armar_fila(celdas[:-1]) == armar_fila(celdas)


def test_rechaza_una_fila_con_columnas_de_menos():
    with pytest.raises(FormatoArchivoInvalidoError, match="3 columnas"):
        armar_fila(["4", "PEREZ, JUAN", "16:30"])
