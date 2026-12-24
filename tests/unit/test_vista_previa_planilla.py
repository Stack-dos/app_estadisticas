"""Tests del componente de vista previa de una planilla de partido (US-217), sin ventana."""

from pathlib import Path
from unittest.mock import MagicMock

import flet as ft
import pytest
from ayudantes_flet import controles, por_clave, textos

from aplicacion.dtos.categoria_dto import CategoriaDTO
from aplicacion.dtos.competencia_dto import CompetenciaDTO
from aplicacion.dtos.ingest_dto import (
    CandidatoAmbiguoDTO,
    Diferencia,
    JugadorAmbiguoImportacionDTO,
    PreviewImportacionListaDTO,
    PreviewImportacionPartidoDTO,
)
from aplicacion.dtos.jugador_dto import JugadorDTO
from infraestructura.ingest.lectores import leer_planilla
from infraestructura.ui.flet.components.vista_previa_lista import OPCION_OTRO_JUGADOR
from infraestructura.ui.flet.components.vista_previa_planilla import (
    TEXTO_BOTON_CONFIRMAR_PLANILLA,
    crear_vista_previa_planilla,
    diferencias_destino_planilla,
    minutos_texto,
    sugerir_destino,
)

PLANILLA = leer_planilla(Path(__file__).parent.parent / "integration" / "fixtures" / "planilla_partido_anonima.xlsx")
ASOCIACION = CompetenciaDTO(idCompetencia=1, nombre="Asociacion", anio=2026, tipo="ASOCIATIVO")
ASOCIACION_2025 = CompetenciaDTO(idCompetencia=2, nombre="ASOCIACIÓN", anio=2025, tipo="ASOCIATIVO")
OTRA = CompetenciaDTO(idCompetencia=3, nombre="Provincial", anio=2026, tipo="PROVINCIAL")
U13MX = CategoriaDTO(idCategoria=5, nombre="u13mx")
U15 = CategoriaDTO(idCategoria=6, nombre="U15")


def lado(nombre_club: str, ambiguos: tuple[JugadorAmbiguoImportacionDTO, ...] = ()) -> PreviewImportacionListaDTO:
    return PreviewImportacionListaDTO(
        nombre_club=nombre_club,
        id_club=None,
        id_competencia=1,
        id_categoria=5,
        creara_club=True,
        habilitara_categoria=True,
        creara_inscripcion=True,
        nuevos=(),
        existentes=(),
        ambiguos=ambiguos,
        ausentes_en_archivo=(),
    )


def ambiguo(indice: int) -> JugadorAmbiguoImportacionDTO:
    candidato = CandidatoAmbiguoDTO(JugadorDTO(nombre_completo="Ana Paz", id=40, anioNacimiento=2012), False, True)
    return JugadorAmbiguoImportacionDTO(indice, "PAZ, ANA", "Ana", "Paz", (candidato,))


def armar(vista_previa: PreviewImportacionPartidoDTO, *, invertir: bool = False, al_confirmar=None) -> ft.Column:
    return crear_vista_previa_planilla(
        PLANILLA,
        vista_previa,
        invertir=invertir,
        selectores=[],
        diferencias_destino=[],
        cuartos=ft.Column(),
        error=ft.Text(),
        al_confirmar=al_confirmar or MagicMock(),
        al_descartar=MagicMock(),
        actualizar=MagicMock(),
    )


def boton_confirmar(raiz: ft.Control) -> ft.FilledButton:
    return next(
        c for c in controles(raiz) if isinstance(c, ft.FilledButton) and c.content == TEXTO_BOTON_CONFIRMAR_PLANILLA
    )


def test_sugiere_la_competencia_por_nombre_y_anio_sin_contar_tildes_ni_mayusculas():
    assert sugerir_destino(PLANILLA, [OTRA, ASOCIACION_2025, ASOCIACION], [U15, U13MX]) == (ASOCIACION, U13MX)


def test_si_el_anio_no_coincide_alcanza_con_el_nombre_y_si_nada_coincide_va_la_primera():
    assert sugerir_destino(PLANILLA, [OTRA, ASOCIACION_2025], [U15]) == (ASOCIACION_2025, U15)
    assert sugerir_destino(PLANILLA, [OTRA], [U15]) == (OTRA, U15)


def test_diferencias_destino_avisa_solo_lo_que_no_coincide():
    assert diferencias_destino_planilla(PLANILLA, ASOCIACION, U13MX) == []
    assert diferencias_destino_planilla(PLANILLA, OTRA, U15) == [
        "competencia: el archivo dice «ASOCIACIÓN» y elegiste «Provincial»",
        "categoría: el archivo dice «U13MX» y elegiste «U15»",
    ]


@pytest.mark.parametrize(("minutos", "texto"), [(13 + 29 / 60, "13:29"), (0, "0:00"), (39.9999, "40:00")])
def test_minutos_como_en_gesdeportiva(minutos, texto):
    assert minutos_texto(minutos) == texto


def test_muestra_el_boxscore_leido_de_los_dos_equipos_con_la_fila_totales():
    vista = armar(PreviewImportacionPartidoDTO(lado("A"), lado("B"), (), False))

    for clave, equipo in (("boxscore_local", PLANILLA.local), ("boxscore_visitante", PLANILLA.visitante)):
        tabla = por_clave(vista, clave)
        assert isinstance(tabla, ft.DataTable)
        assert len(tabla.rows) == len(equipo.jugadores) + 1
        assert tabla.rows[-1].cells[2].content.value == str(equipo.totales.puntos)
    assert boton_confirmar(vista).disabled is False
    assert "Lista para importar" in textos(vista)


def test_invertir_cambia_el_orden_de_las_tablas():
    vista = armar(PreviewImportacionPartidoDTO(lado("B"), lado("A"), (), False), invertir=True)

    tabla_local = por_clave(vista, "boxscore_local")
    assert isinstance(tabla_local, ft.DataTable)
    assert len(tabla_local.rows) == len(PLANILLA.visitante.jugadores) + 1
    assert f"Local: {PLANILLA.visitante.club} · Visitante: {PLANILLA.local.club}" in textos(vista)


@pytest.mark.parametrize(
    ("diferencias", "ya_cargado", "aviso"),
    [
        ((Diferencia("A", "puntos", 30, 35),), False, "• A, columna puntos: suma 30, TOTALES 35"),
        ((), True, "Este partido ya está cargado: mismos clubes, fecha, competencia y categoría."),
    ],
)
def test_totales_distintos_o_partido_ya_cargado_bloquean_confirmar(diferencias, ya_cargado, aviso):
    vista = armar(PreviewImportacionPartidoDTO(lado("A"), lado("B"), diferencias, ya_cargado))

    assert aviso in textos(vista)
    assert boton_confirmar(vista).disabled is True


def test_confirmar_se_habilita_al_resolver_los_ambiguos_de_cada_equipo_y_los_envia_por_separado():
    al_confirmar = MagicMock()
    vista = armar(
        PreviewImportacionPartidoDTO(lado("A", (ambiguo(0),)), lado("B", (ambiguo(0),)), (), False),
        al_confirmar=al_confirmar,
    )
    assert boton_confirmar(vista).disabled is True
    assert "Falta resolver 2 nombres" in textos(vista)

    for clave, valor in (("ambiguo_local_0", "40"), ("ambiguo_visitante_0", OPCION_OTRO_JUGADOR)):
        desplegable = por_clave(vista, clave)
        assert isinstance(desplegable, ft.Dropdown)
        desplegable.value = valor
        desplegable.on_select()
    boton_confirmar(vista).on_click()

    assert boton_confirmar(vista).disabled is False
    al_confirmar.assert_called_once_with({0: 40}, {0: None})
