"""Tests del lector del listado "Jugadores" en Excel (US-206), contra el fixture anonimizado y hojas armadas a mano."""

import shutil
import zipfile
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.lectores import LECTORES_LISTADO, leer_listado
from infraestructura.ingest.listado_jugadores_excel import leer_listado_excel

FIXTURE = Path(__file__).parents[1] / "integration" / "fixtures" / "listado_jugadores_anonimo.xlsx"
TITULO = "Jugadores - CLUB A - U13 - CORDOBA - ASOCIACIÓN - 2026 - FEDERACION - 2026"


def _guardar_hoja(ruta: Path, filas: list[tuple]) -> Path:
    """Crea un .xlsx con esas filas (None = celda vacia), para probar casos que el fixture no tiene."""
    libro = Workbook()
    for fila in filas:
        libro.active.append(fila)
    libro.save(ruta)
    return ruta


def _fixture_con(tmp_path: Path, **celdas: str | None) -> Path:
    """Copia del fixture con algunas celdas cambiadas, p. ej. `_fixture_con(tmp_path, A6=None)`."""
    libro = load_workbook(FIXTURE)
    for coordenada, valor in celdas.items():
        libro.active[coordenada] = valor
    ruta = tmp_path / "listado.xlsx"
    libro.save(ruta)
    return ruta


def test_lee_el_titulo_del_fixture():
    listado = leer_listado_excel(FIXTURE)

    assert (listado.club, listado.categoria, listado.ciudad, listado.competencia) == (
        "UNIVERSITARIO",
        "INFANTILES MIXTO",
        "CORDOBA",
        "ASOCIACIÓN",
    )
    assert (listado.temporada, listado.organizador, listado.anio) == (
        "2026",
        "FEDERACION DE BASQUETBOL DE LA PROVINCIA DE CORDOBA",
        "2026",
    )


def test_lee_todos_los_nombres_en_orden_y_limpios():
    nombres = leer_listado_excel(FIXTURE).nombres

    assert len(nombres) == 20
    assert nombres[0] == "ACOSTA RIVERO, TOMÁS IGNACIO"
    assert nombres[4] == "ESPINOSA, JULIÁN ANDRÉS"  # en el archivo tiene un espacio al final
    assert nombres[-1] == "TORRES, DANTE EMILIANO"


def test_incluye_a_los_jugadores_con_cero_partidos():
    nombres = leer_listado_excel(FIXTURE).nombres

    assert {"OLMEDO RUIZ, GONZALO", "ROMERO, ÍÑIGO SEBASTIÁN", "SALAS, NAHUEL ARIEL"} <= set(nombres)


def test_busca_el_encabezado_por_texto_en_cualquier_fila_y_columna(tmp_path):
    ruta = _guardar_hoja(
        tmp_path / "corrido.xlsx",
        [
            (None, None, TITULO),
            (None,),
            (None, "Partidos jugados", " Apellidos y Nombre "),
            (None, "3", "PEREZ, JUAN"),
        ],
    )

    assert leer_listado_excel(ruta).nombres == ("PEREZ, JUAN",)


def test_saltea_filas_y_celdas_vacias_entre_los_nombres(tmp_path):
    ruta = _guardar_hoja(
        tmp_path / "huecos.xlsx",
        [(TITULO,), ("Apellidos y Nombre",), ("PEREZ, JUAN",), (None,), ("   ",), ("GOMEZ, ANA",), (None, None, "")],
    )

    assert leer_listado_excel(ruta).nombres == ("PEREZ, JUAN", "GOMEZ, ANA")


def test_sin_titulo_lanza_error(tmp_path):
    with pytest.raises(FormatoArchivoInvalidoError, match="título"):
        leer_listado_excel(_fixture_con(tmp_path, A6=None))


def test_con_un_titulo_mal_armado_dice_lo_que_leyo(tmp_path):
    with pytest.raises(FormatoArchivoInvalidoError, match="Se leyó: 'Jugadores - UNIVERSITARIO'"):
        leer_listado_excel(_fixture_con(tmp_path, A6="Jugadores - UNIVERSITARIO"))


def test_sin_el_encabezado_lanza_error(tmp_path):
    with pytest.raises(FormatoArchivoInvalidoError, match="Apellidos y Nombre"):
        leer_listado_excel(_fixture_con(tmp_path, A10="Nombre"))


def test_un_encabezado_antes_del_titulo_no_cuenta(tmp_path):
    ruta = _guardar_hoja(tmp_path / "invertido.xlsx", [("Apellidos y Nombre",), (TITULO,), ("PEREZ, JUAN",)])

    with pytest.raises(FormatoArchivoInvalidoError, match="Apellidos y Nombre"):
        leer_listado_excel(ruta)


def test_un_archivo_que_no_es_excel_lanza_error(tmp_path):
    ruta = tmp_path / "texto.xlsx"
    ruta.write_text("esto no es un excel")

    with pytest.raises(FormatoArchivoInvalidoError, match=r"texto\.xlsx"):
        leer_listado_excel(ruta)


def test_un_zip_que_no_es_excel_lanza_error(tmp_path):
    ruta = tmp_path / "comprimido.xlsx"
    with zipfile.ZipFile(ruta, "w") as archivo:
        archivo.writestr("otra_cosa.txt", "x")

    with pytest.raises(FormatoArchivoInvalidoError, match=r"comprimido\.xlsx"):
        leer_listado_excel(ruta)


# --- leer_listado: elige el lector por la extension ---


def test_leer_listado_usa_el_lector_de_excel_para_xlsx():
    assert leer_listado(FIXTURE) == leer_listado_excel(FIXTURE)


def test_la_extension_no_distingue_mayusculas(tmp_path):
    ruta = Path(shutil.copy(FIXTURE, tmp_path / "LISTADO.XLSX"))

    assert leer_listado(ruta).club == "UNIVERSITARIO"


@pytest.mark.parametrize("nombre", ["listado.txt", "listado.xls", "listado"])
def test_una_extension_desconocida_lanza_error_sin_abrir_el_archivo(tmp_path, nombre):
    # El archivo no existe: si se intentara abrir, el error seria FileNotFoundError
    with pytest.raises(FormatoArchivoInvalidoError, match=r"Formato no soportado.*\.xlsx"):
        leer_listado(tmp_path / nombre)


def test_las_extensiones_registradas_empiezan_con_punto_y_van_en_minusculas():
    assert all(ext.startswith(".") and ext == ext.lower() for ext in LECTORES_LISTADO)
