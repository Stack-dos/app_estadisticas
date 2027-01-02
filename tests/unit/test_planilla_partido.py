"""Tests de lo comun a los lectores de la planilla de partido (US-201)."""

from dataclasses import replace

import pytest

from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.planilla_partido import (
    armar_fila,
    convertir_entero,
    convertir_minutos,
    convertir_tiros,
    separar_titulo,
)

CLUBES = ("CLUB A", "CLUB B")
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
    titulo = separar_titulo(TITULO, CLUBES)

    assert (titulo.local, titulo.visitante) == ("CLUB A", "CLUB B")
    assert (titulo.categoria, titulo.ciudad, titulo.competencia) == ("U13MX", "CORDOBA", "ASOCIACIÓN")
    assert (titulo.temporada, titulo.organizador, titulo.anio) == ("2026", "CABB", "2025")


def test_limpia_los_espacios_de_mas_del_titulo():
    con_espacios = "  " + TITULO.replace(" vs ", "  vs   ").replace("U13MX", " U13MX ")

    assert separar_titulo(con_espacios, CLUBES) == separar_titulo(TITULO, CLUBES)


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
    assert separar_titulo(titulo, CLUBES) == separar_titulo(TITULO, CLUBES)


def test_un_guion_pegado_de_los_dos_lados_es_parte_del_dato():
    titulo = separar_titulo(TITULO.replace("CLUB A", "MACABI-NOAR"), ("MACABI-NOAR", "CLUB B"))

    assert titulo.local == "MACABI-NOAR"


@pytest.mark.parametrize(
    ("local", "visitante"),
    [
        ("9 DE JULIO - Las Perdices", "EL CEIBO - San Francisco"),
        ("9 DE JULIO - Las Perdices", "CULTURAL ARROYITO"),
        ("CULTURAL ARROYITO", "9 DE JULIO - Las Perdices"),
    ],
)
@pytest.mark.parametrize("al_reves", [False, True])
def test_lee_el_titulo_de_las_ligas_provinciales(local, visitante, al_reves):
    """El club trae su ciudad separada por un guion y el titulo no tiene el dato CIUDAD."""
    clubes = (visitante, local) if al_reves else (local, visitante)
    texto = f"Estadísticas - {local} vs {visitante} - U13F - FEDERACIÓN- Ligas Prov. de Clubes 2026 - CABB - 2026"

    titulo = separar_titulo(texto, clubes)

    assert (titulo.local, titulo.visitante) == (local, visitante)
    assert (titulo.categoria, titulo.ciudad, titulo.competencia) == ("U13F", "", "FEDERACIÓN")
    assert (titulo.temporada, titulo.organizador, titulo.anio) == ("Ligas Prov. de Clubes 2026", "CABB", "2026")


def test_el_guion_del_club_puede_tener_otros_espacios_en_el_titulo():
    titulo = separar_titulo(TITULO.replace("CLUB A", "TIRO- Morteros"), ("TIRO - Morteros", "CLUB B"))

    assert titulo.local == "TIRO - Morteros"


@pytest.mark.parametrize(
    "titulo",
    [
        "",
        TITULO.replace("Estadísticas", "Jugadores"),
        TITULO.removesuffix(" - 2025"),
        TITULO + " - OTRO",
        TITULO.removesuffix(" - CABB - 2025"),
        TITULO.replace("U13MX", " "),
    ],
)
def test_rechaza_un_titulo_con_otro_formato(titulo):
    with pytest.raises(FormatoArchivoInvalidoError, match="título de la planilla"):
        separar_titulo(titulo, CLUBES)


@pytest.mark.parametrize(
    "titulo",
    [
        TITULO.replace(" vs ", " "),
        TITULO.replace("CLUB A vs", "vs"),
        TITULO.replace("vs CLUB B", "vs"),
        TITULO.replace("CLUB B", "CLUB B vs CLUB C"),
        TITULO.replace("CLUB B", "CLUB BB"),
    ],
)
def test_rechaza_un_titulo_que_no_nombra_a_los_dos_clubes(titulo):
    with pytest.raises(FormatoArchivoInvalidoError, match=r"'CLUB A' y 'CLUB B'.*no son los del título"):
        separar_titulo(titulo, CLUBES)


@pytest.mark.parametrize("texto", ["", "-1", "1.5", "1/8", "abc"])
def test_rechaza_un_entero_con_otro_formato(texto):
    with pytest.raises(FormatoArchivoInvalidoError, match="número entero"):
        convertir_entero(texto)


def test_el_error_de_una_fila_dice_de_quien_es():
    celdas = ["4", "PEREZ, JUAN ", "", "2", "1/1", "100", "0/0", "0", "0/0", "0", *["0"] * 12]

    with pytest.raises(FormatoArchivoInvalidoError, match=r"PEREZ, JUAN.*mm:ss"):
        armar_fila(celdas)


def _celdas(num: str = "4", nombre: str = "PEREZ, JUAN", val: str = "5", mas_menos: str = "3") -> list[str]:
    return [num, nombre, "16:30", "2", "1/1", "100", "0/0", "0", "0/0", "0", *map(str, range(10)), val, mas_menos]


def test_una_fila_de_21_columnas_da_lo_mismo_que_una_de_22_sin_mas_menos():
    assert armar_fila(_celdas()[:-1]) == replace(armar_fila(_celdas()), masMenos=None)


@pytest.mark.parametrize(("texto", "valor"), [("-12", -12), ("0", 0), ("+3", 3), ("", None)])
def test_val_y_mas_menos_aceptan_negativos_y_vacio_no_es_cero(texto, valor):
    fila = armar_fila(_celdas(val=texto, mas_menos=texto))

    assert (fila.valoracion, fila.masMenos) == (valor, valor)


@pytest.mark.parametrize(("texto", "dorsal"), [("0", "0"), ("00", "00"), ("14", "14"), ("", None)])
def test_el_dorsal_se_guarda_como_viene(texto, dorsal):
    assert armar_fila(_celdas(num=texto)).dorsal == dorsal


@pytest.mark.parametrize("dato", [{"num": "4B"}, {"num": "-4"}, {"val": "x"}, {"val": "1.5"}, {"mas_menos": "--"}])
def test_un_dorsal_val_o_mas_menos_que_no_es_numero_se_rechaza(dato):
    with pytest.raises(FormatoArchivoInvalidoError, match=r"PEREZ, JUAN.*número entero"):
        armar_fila(_celdas(**dato))


def test_solo_se_sabe_quien_fue_titular_si_el_formato_lo_marca():
    titular = armar_fila(_celdas(nombre="*PEREZ, JUAN"), marca_titulares=True)

    assert (titular.nombre, titular.titular) == ("PEREZ, JUAN", True)
    assert armar_fila(_celdas(), marca_titulares=True).titular is False
    assert armar_fila(_celdas()).titular is None


def test_la_fila_totales_no_tiene_datos_de_un_jugador():
    fila = armar_fila(_celdas(num="", nombre="TOTALES", val="-60", mas_menos="0"), marca_titulares=True)

    assert (fila.dorsal, fila.titular, fila.valoracion, fila.masMenos) == (None, None, None, None)


def test_rechaza_una_fila_con_columnas_de_menos():
    with pytest.raises(FormatoArchivoInvalidoError, match="3 columnas"):
        armar_fila(["4", "PEREZ, JUAN", "16:30"])
