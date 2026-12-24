"""Tests del componente de vista previa de la importacion de una lista (US-213), sin ventana."""

from unittest.mock import MagicMock

import flet as ft
import pytest
from ayudantes_flet import boton, controles, por_clave, textos

from aplicacion.dtos.categoria_dto import CategoriaDTO
from aplicacion.dtos.competencia_dto import CompetenciaDTO
from aplicacion.dtos.ingest_dto import (
    CandidatoAmbiguoDTO,
    JugadorAmbiguoImportacionDTO,
    JugadorExistenteImportacionDTO,
    JugadorNuevoImportacionDTO,
    ListadoJugadoresDTO,
    PreviewImportacionListaDTO,
)
from aplicacion.dtos.jugador_dto import JugadorDTO
from infraestructura.ui.flet.components.vista_previa_lista import (
    OPCION_OTRO_JUGADOR,
    TABLA_VISTA_PREVIA,
    TEXTO_BOTON_CONFIRMAR_IMPORTACION,
    crear_vista_previa_lista,
    diferencias_destino,
)

LISTADO = ListadoJugadoresDTO(
    club="ATENAS",
    categoria="U13 MIXTO",
    ciudad="CORDOBA",
    competencia="ASOCIACIÓN",
    temporada="2026",
    organizador="FEDERACION",
    anio="2026",
    nombres=(),
)
ASOCIACION = CompetenciaDTO(idCompetencia=10, nombre="Asociacion", anio=2026, tipo="PROVINCIAL")
U13 = CategoriaDTO(idCategoria=2, nombre="U13 Mixto")


def _jugador(id_jugador: int, nombre: str) -> JugadorDTO:
    return JugadorDTO(nombre_completo=nombre, id=id_jugador, anioNacimiento=None)


def _existente(indice: int, nombre: str, *, en_lista: bool, revincular: bool) -> JugadorExistenteImportacionDTO:
    return JugadorExistenteImportacionDTO(
        indice=indice, jugador=_jugador(indice, nombre), ya_en_lista=en_lista, requiere_revincular=revincular
    )


def _ambiguo(indice: int, id_candidato: int, *, en_lista: bool) -> JugadorAmbiguoImportacionDTO:
    candidato = CandidatoAmbiguoDTO(_jugador(id_candidato, "Juan Perez"), en_lista, tiene_vinculo_vigente=True)
    return JugadorAmbiguoImportacionDTO(indice, "PEREZ, JUAN", "JUAN", "PEREZ", (candidato,))


def _vista_previa(**cambios) -> PreviewImportacionListaDTO:
    datos = {
        "nombre_club": "Atenas",
        "id_club": 7,
        "id_competencia": 10,
        "id_categoria": 2,
        "creara_club": False,
        "habilitara_categoria": False,
        "creara_inscripcion": False,
        "nuevos": (),
        "existentes": (),
        "ambiguos": (),
        "ausentes_en_archivo": (),
    }
    return PreviewImportacionListaDTO(**{**datos, **cambios})


def _crear(vista_previa: PreviewImportacionListaDTO, **cambios) -> ft.Column:
    argumentos = {
        "origen": "ATENAS",
        "selectores_destino": [],
        "diferencias": [],
        "error": ft.Text(),
        "al_confirmar": MagicMock(),
        "al_descartar": MagicMock(),
        "actualizar": MagicMock(),
    }
    return crear_vista_previa_lista(vista_previa, **{**argumentos, **cambios})


def _elegir(vista: ft.Column, indice: int, valor: str) -> None:
    desplegable = por_clave(vista, f"ambiguo_{indice}")
    desplegable.value = valor
    desplegable.on_select()


def test_el_destino_coincide_sin_contar_mayusculas_ni_tildes():
    assert diferencias_destino(LISTADO, ASOCIACION, U13, "Atenas") == []


@pytest.mark.parametrize(
    ("competencia", "categoria", "club", "dato"),
    [
        (CompetenciaDTO(1, "Provincial", 2026, "PROVINCIAL"), U13, "Atenas", "competencia"),
        (CompetenciaDTO(1, "Asociacion", 2027, "PROVINCIAL"), U13, "Atenas", "año"),
        (ASOCIACION, CategoriaDTO(3, "U15"), "Atenas", "categoría"),
        (ASOCIACION, U13, "Instituto", "club"),
    ],
)
def test_avisa_que_dato_del_destino_no_coincide(competencia, categoria, club, dato):
    diferencias = diferencias_destino(LISTADO, competencia, categoria, club)

    assert [d.split(":")[0] for d in diferencias] == [dato]


def test_muestra_las_diferencias_solo_si_hay():
    assert not any("Revisá el destino" in t for t in textos(_crear(_vista_previa())))

    vista = _crear(_vista_previa(), diferencias=["categoría: no coincide"])

    assert any("Revisá el destino" in t for t in textos(vista))
    assert "• categoría: no coincide" in textos(vista)


def test_una_sola_tabla_en_el_orden_del_archivo_con_lo_que_va_a_pasar():
    vista = _crear(
        _vista_previa(
            nuevos=(JugadorNuevoImportacionDTO(indice=1, nombre="Ana", apellido="Gomez"),),
            existentes=(
                _existente(0, "Leo Ruiz", en_lista=False, revincular=False),
                _existente(2, "Tomas Sosa", en_lista=True, revincular=False),
                _existente(3, "Ivan Paz", en_lista=False, revincular=True),
            ),
        )
    )

    tabla = por_clave(vista, TABLA_VISTA_PREVIA)
    assert [textos(fila) for fila in tabla.rows] == [
        ["Leo Ruiz", "Existente: se agrega a la lista"],
        ["Ana Gomez", "Nuevo: se da de alta y se agrega"],
        ["Tomas Sosa", "Ya está en la lista"],
        ["Ivan Paz", "Existente: se vuelve a vincular al club y se agrega a la lista"],
    ]
    assert {"1 nuevo", "3 existentes", "Se agregan 3 jugadores a la lista"} <= set(textos(vista))
    assert not any("por resolver" in t for t in textos(vista))


def test_confirmar_se_habilita_al_resolver_todos_los_ambiguos():
    al_confirmar, actualizar = MagicMock(), MagicMock()
    vista = _crear(
        _vista_previa(ambiguos=(_ambiguo(0, 50, en_lista=True), _ambiguo(1, 60, en_lista=False))),
        al_confirmar=al_confirmar,
        actualizar=actualizar,
    )
    confirmar = boton(vista, TEXTO_BOTON_CONFIRMAR_IMPORTACION)
    assert confirmar.disabled is True
    assert {"2 por resolver", "Falta resolver 2 nombres"} <= set(textos(vista))

    _elegir(vista, 0, "50")
    assert confirmar.disabled is True
    assert {"1 por resolver", "Falta resolver 1 nombre"} <= set(textos(vista))

    _elegir(vista, 1, OPCION_OTRO_JUGADOR)
    assert confirmar.disabled is False
    assert "Se agrega 1 jugador a la lista" in textos(vista)  # el 50 ya estaba
    assert actualizar.call_count == 2

    confirmar.on_click()
    al_confirmar.assert_called_once_with({0: 50, 1: None}, [])


def test_los_ausentes_van_en_un_desplegable_cerrado():
    vista = _crear(_vista_previa(ausentes_en_archivo=(_jugador(1, "Leo Ruiz"),)))

    plegable = next(c for c in controles(vista) if isinstance(c, ft.ExpansionTile))
    assert not plegable.expanded
    assert "Leo Ruiz" in textos(plegable)
