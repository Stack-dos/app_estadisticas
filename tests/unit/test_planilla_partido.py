"""Tests de lo comun a los lectores de la planilla de partido (US-201)."""

import pytest

from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.planilla_partido import convertir_minutos, convertir_tiros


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
