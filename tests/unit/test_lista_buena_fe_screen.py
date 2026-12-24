"""Tests unitarios de `ListaBuenaFeScreen` (US-107; alta masiva de la US-113) sin ventana, con mocks."""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import flet as ft
import pytest
from ayudantes_flet import boton, casilla, controles, desplegable, por_clave, textos
from dobles_prueba import UnidadDeTrabajoFalsa

from aplicacion.casos_uso.agregar_jugador_lista import AgregarJugadorAListaBuenaFeUseCase
from aplicacion.casos_uso.agregar_jugadores_lista import AgregarJugadoresAListaBuenaFeUseCase
from aplicacion.casos_uso.crear_categoria import CrearCategoriaUseCase
from aplicacion.casos_uso.crear_club import CrearClubUseCase
from aplicacion.casos_uso.crear_competencia import CrearCompetenciaUseCase
from aplicacion.casos_uso.eliminar_inscripcion import EliminarInscripcionUseCase
from aplicacion.casos_uso.importar_lista_buena_fe import ImportarListaBuenaFeUseCase
from aplicacion.casos_uso.listar_categorias import ListarCategoriasUseCase
from aplicacion.casos_uso.listar_competencias import ListarCompetenciasUseCase
from aplicacion.casos_uso.listar_inscripciones_club import ListarInscripcionesClubUseCase
from aplicacion.casos_uso.listar_jugador_club import ListarJugadoresClubUseCase
from aplicacion.casos_uso.listar_lista_buena_fe import ListarListaBuenaFeUseCase
from aplicacion.casos_uso.quitar_jugador_lista import QuitarJugadorDeListaBuenaFeUseCase
from aplicacion.casos_uso.registrar_jugador import RegistrarJugadorUseCase
from aplicacion.casos_uso.vaciar_lista_buena_fe import VaciarListaBuenaFeUseCase
from aplicacion.casos_uso.vincular_jugador_club import VincularJugadorAClubUseCase
from aplicacion.dtos.auth_dto import UsuarioDTO
from aplicacion.dtos.categoria_dto import CategoriaDTO, CrearCategoriaDTO
from aplicacion.dtos.club_dto import ClubDTO, CrearClubDTO, VincularJugadorClubDTO
from aplicacion.dtos.competencia_dto import CompetenciaDTO, CrearCompetenciaDTO, InscripcionDTO
from aplicacion.dtos.ingest_dto import (
    CandidatoAmbiguoDTO,
    JugadorAmbiguoImportacionDTO,
    JugadorExistenteImportacionDTO,
    JugadorNuevoImportacionDTO,
    JugadorRepetidoImportacionDTO,
    PreviewImportacionListaDTO,
    ResultadoImportacionListaDTO,
)
from aplicacion.dtos.jugador_dto import CrearJugadorDTO, JugadorDTO
from aplicacion.dtos.lista_buena_fe_dto import (
    AgregarJugadoresListaDTO,
    JugadorEnListaDTO,
    JugadorRechazadoDTO,
    QuitarJugadorListaDTO,
    ResultadoAgregarJugadoresDTO,
)
from aplicacion.servicios.sesion_almacen import SesionAlmacen
from aplicacion.servicios.session_manager import SessionManager
from dominio.exceptions import DatoInvalidoError
from infraestructura.ingest import lectores
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.repositorios.sqlite_club_repositorio import SqliteClubRepositorio
from infraestructura.repositorios.sqlite_competencia_repositorio import SqliteCompetenciaRepositorio
from infraestructura.repositorios.sqlite_jugador_repositorio import SqliteJugadorRepositorio
from infraestructura.ui.flet.components.vista_previa_lista import (
    OPCION_OTRO_JUGADOR,
    TEXTO_BOTON_CONFIRMAR_IMPORTACION,
    TEXTO_BOTON_DESCARTAR_IMPORTACION,
)
from infraestructura.ui.flet.errores import MENSAJE_ERROR_INESPERADO
from infraestructura.ui.flet.screens.lista_buena_fe_screen import (
    CASILLAS_PLANTEL,
    LISTA_VACIA,
    PANEL_IMPORTACION,
    PLANTEL_COMPLETO,
    PLANTEL_VACIO,
    SIN_INSCRIPCIONES,
    TABLA_LISTA_BUENA_FE,
    TEXTO_BOTON_IMPORTAR,
    crear_lista_buena_fe_view,
    extensiones_listado,
)

FIXTURE_EXCEL = Path(__file__).parent.parent / "integration" / "fixtures" / "listado_jugadores_anonimo.xlsx"

LIGA = CompetenciaDTO(idCompetencia=10, nombre="Liga", anio=2026, tipo="PROVINCIAL")
U21 = CategoriaDTO(idCategoria=2, nombre="U21")
INSCRIPCION = InscripcionDTO(idInscripcion=5, idClub=7, idCategoria=2, idCompetencia=10, idListaBuenaFe=8)
MANU = JugadorDTO(nombre_completo="Manu Ginobili", id=1, anioNacimiento=1977)
SCOLA = JugadorDTO(nombre_completo="Luis Scola", id=2, anioNacimiento=1980)
FACU = JugadorDTO(nombre_completo="Facundo Campazzo", id=3, anioNacimiento=None)


@pytest.fixture
def page():
    return MagicMock(spec=ft.Page)


@pytest.fixture
def sesion():
    sesion = SessionManager(MagicMock(spec=SesionAlmacen))
    sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    sesion.set_active_club(ClubDTO(idClub=7, nombre="Atenas"))
    return sesion


@pytest.fixture
def mocks():
    listar_ins = MagicMock(spec=ListarInscripcionesClubUseCase)
    listar_ins.ejecutar.return_value = [INSCRIPCION]
    listar_comp = MagicMock(spec=ListarCompetenciasUseCase)
    listar_comp.ejecutar.return_value = [LIGA]
    listar_cat = MagicMock(spec=ListarCategoriasUseCase)
    listar_cat.ejecutar.return_value = [U21]
    listar_lista = MagicMock(spec=ListarListaBuenaFeUseCase)
    listar_lista.ejecutar.return_value = [MANU, SCOLA]
    listar_jugadores = MagicMock(spec=ListarJugadoresClubUseCase)
    listar_jugadores.ejecutar.return_value = [MANU, SCOLA, FACU]
    agregar = MagicMock(spec=AgregarJugadoresAListaBuenaFeUseCase)
    agregar.ejecutar.return_value = ResultadoAgregarJugadoresDTO(agregados=[3])
    quitar = MagicMock(spec=QuitarJugadorDeListaBuenaFeUseCase)
    quitar.ejecutar.return_value = JugadorEnListaDTO(idListaBuenaFe=8, idInscripcion=5, idJugador=1)
    vaciar = MagicMock(spec=VaciarListaBuenaFeUseCase)
    vaciar.ejecutar.return_value = 2
    eliminar_ins = MagicMock(spec=EliminarInscripcionUseCase)
    eliminar_ins.ejecutar.return_value = True
    importar = MagicMock(spec=ImportarListaBuenaFeUseCase)
    selector = MagicMock(spec=ft.FilePicker)
    selector.pick_files = AsyncMock(return_value=[])
    return {
        "listar_ins": listar_ins,
        "listar_comp": listar_comp,
        "listar_cat": listar_cat,
        "listar_lista": listar_lista,
        "listar_jugadores": listar_jugadores,
        "agregar": agregar,
        "quitar": quitar,
        "vaciar": vaciar,
        "eliminar_ins": eliminar_ins,
        "importar": importar,
        "selector": selector,
    }


@pytest.fixture
def armar(page, mocks, sesion):
    return lambda: crear_lista_buena_fe_view(
        page,
        mocks["listar_ins"],
        mocks["listar_comp"],
        mocks["listar_cat"],
        mocks["listar_lista"],
        mocks["listar_jugadores"],
        mocks["agregar"],
        mocks["quitar"],
        mocks["vaciar"],
        mocks["eliminar_ins"],
        mocks["importar"],
        sesion,
        selector_archivo=mocks["selector"],
    )


def _errores_visibles(vista: ft.View) -> list[str]:
    return [c.value for c in controles(vista) if isinstance(c, ft.Text) and c.color == ft.Colors.ERROR and c.value]


def _visibles(raiz: ft.BaseControl) -> list[ft.BaseControl]:
    """Los controles que se ven: descarta los que estan dentro de uno oculto."""
    ocultos = {id(hijo) for c in controles(raiz) if not getattr(c, "visible", True) for hijo in controles(c)}
    return [c for c in controles(raiz) if id(c) not in ocultos]


def _confirmar_ultimo_dialogo(page: MagicMock) -> None:
    dialogo = page.show_dialog.call_args.args[0]
    assert isinstance(dialogo, ft.AlertDialog)
    dialogo.actions[1].on_click()


def test_carga_inscripcion_y_lista_de_jugadores(armar, mocks):
    vista = armar()

    mocks["listar_lista"].ejecutar.assert_called_once_with(5)
    mocks["listar_jugadores"].ejecutar.assert_called_once_with(7)
    contenido = textos(por_clave(vista, TABLA_LISTA_BUENA_FE))
    assert "Manu Ginobili" in contenido
    assert "Luis Scola" in contenido


def _casillas(vista: ft.View) -> list[ft.Checkbox]:
    return [c for c in controles(por_clave(vista, CASILLAS_PLANTEL)) if isinstance(c, ft.Checkbox)]


def test_solo_ofrece_los_jugadores_del_plantel_que_no_estan_en_la_lista(armar):
    vista = armar()

    assert [c.label for c in _casillas(vista)] == ["Facundo Campazzo"]


def test_agregar_varios_seleccionados_de_una_vez(armar, mocks, page):
    mocks["listar_lista"].ejecutar.return_value = [MANU]
    mocks["agregar"].ejecutar.return_value = ResultadoAgregarJugadoresDTO(agregados=[2, 3])
    vista = armar()
    scola, facu = _casillas(vista)
    assert [scola.label, facu.label] == ["Luis Scola (1980)", "Facundo Campazzo"]

    scola.value = True
    facu.value = True
    facu.on_change()
    assert boton(vista, "Agregar seleccionados (2)")  # el boton cuenta cuantos van

    boton(vista, "Agregar seleccionados (2)").on_click()

    mocks["agregar"].ejecutar.assert_called_once_with(AgregarJugadoresListaDTO(idInscripcion=5, idJugadores=[2, 3]))
    assert "Se agregaron 2 jugadores a la lista." in textos(vista)
    assert mocks["listar_lista"].ejecutar.call_count == 2  # refresca la lista
    page.update.assert_called()


def test_seleccionar_todos_marca_cada_casilla(armar, mocks):
    mocks["listar_lista"].ejecutar.return_value = []
    vista = armar()

    todos = casilla(vista, "Seleccionar todos")
    todos.value = True
    todos.on_change()

    assert all(c.value for c in _casillas(vista))
    assert boton(vista, "Agregar seleccionados (3)")


def test_informa_los_rechazados_con_su_motivo_sin_frenar_al_resto(armar, mocks):
    mocks["listar_lista"].ejecutar.return_value = []
    mocks["agregar"].ejecutar.return_value = ResultadoAgregarJugadoresDTO(
        agregados=[1], rechazados=[JugadorRechazadoDTO(idJugador=2, motivo="El jugador ya esta en la lista")]
    )
    vista = armar()
    for c in _casillas(vista)[:2]:
        c.value = True

    boton(vista, "Agregar seleccionados").on_click()

    assert "Se agregó 1 jugador a la lista." in textos(vista)
    assert "Luis Scola: El jugador ya esta en la lista" in _errores_visibles(vista)


def test_sin_seleccion_muestra_el_error_del_caso_de_uso(armar, mocks):
    mocks["agregar"].ejecutar.side_effect = DatoInvalidoError("Elegí al menos un jugador para agregar a la lista.")
    vista = armar()

    boton(vista, "Agregar seleccionados").on_click()

    assert "Elegí al menos un jugador para agregar a la lista." in _errores_visibles(vista)


def test_plantel_completo_o_vacio_lo_avisa_y_deshabilita_agregar(armar, mocks):
    mocks["listar_lista"].ejecutar.return_value = [MANU, SCOLA, FACU]
    vista = armar()
    assert PLANTEL_COMPLETO in textos(por_clave(vista, CASILLAS_PLANTEL))
    assert boton(vista, "Agregar seleccionados").disabled

    mocks["listar_jugadores"].ejecutar.return_value = []
    mocks["listar_lista"].ejecutar.return_value = []
    assert PLANTEL_VACIO in textos(por_clave(armar(), CASILLAS_PLANTEL))


def test_cada_boton_quitar_usa_su_propio_jugador(armar, mocks):
    vista = armar()
    tabla = por_clave(vista, TABLA_LISTA_BUENA_FE)
    assert isinstance(tabla, ft.DataTable)

    boton_quitar_manu = tabla.rows[0].cells[2].content
    assert isinstance(boton_quitar_manu, ft.TextButton)
    boton_quitar_manu.on_click()

    mocks["quitar"].ejecutar.assert_called_once_with(QuitarJugadorListaDTO(idInscripcion=5, idJugador=1))


def test_vaciar_lista_y_dar_de_baja_inscripcion_piden_confirmacion(armar, mocks, page):
    vista = armar()

    boton(vista, "Vaciar lista").on_click()
    _confirmar_ultimo_dialogo(page)
    mocks["vaciar"].ejecutar.assert_called_once_with(5)

    boton(vista, "Dar de baja inscripción").on_click()
    _confirmar_ultimo_dialogo(page)
    mocks["eliminar_ins"].ejecutar.assert_called_once_with(5)


def test_error_inesperado_al_agregar_muestra_mensaje_generico(armar, mocks):
    mocks["agregar"].ejecutar.side_effect = OSError("error inesperado")
    vista = armar()
    _casillas(vista)[0].value = True

    boton(vista, "Agregar seleccionados").on_click()

    assert MENSAJE_ERROR_INESPERADO in _errores_visibles(vista)


# ----------------------------------------------------------------------------- US-213: importar desde archivo


def _archivo_elegido(ruta: Path) -> list[ft.FilePickerFile]:
    return [ft.FilePickerFile(id=1, name=ruta.name, size=100, path=str(ruta))]


def test_construir_vista_no_accede_a_page_services_con_views_vacio(mocks, sesion):
    """Regresion Flet 1.1.3: `page.services` lanza `views list is empty.` si se lee antes de agregar la vista."""
    page_realista = MagicMock(spec=ft.Page)
    type(page_realista).services = property(lambda _self: (_ for _ in ()).throw(RuntimeError("views list is empty.")))

    vista = crear_lista_buena_fe_view(
        page_realista,
        mocks["listar_ins"],
        mocks["listar_comp"],
        mocks["listar_cat"],
        mocks["listar_lista"],
        mocks["listar_jugadores"],
        mocks["agregar"],
        mocks["quitar"],
        mocks["vaciar"],
        mocks["eliminar_ins"],
        mocks["importar"],
        sesion,
        selector_archivo=mocks["selector"],
    )

    assert mocks["selector"] in vista.services


def test_el_selector_de_archivos_no_lleva_key(armar, mocks):
    """Con una `key` fija, la segunda visita a la pantalla no se dibujaba (Flet 1.1.3)."""
    mocks["selector"] = None  # sin selector inyectado, la pantalla crea el suyo como en la app real

    [selector] = armar().services

    assert isinstance(selector, ft.FilePicker)
    assert selector.key is None


def test_boton_importar_usa_extensiones_dinamicas_de_leer_listado(armar, mocks, monkeypatch):
    """AC1: el FilePicker arma su filtro desde LECTORES_LISTADO sin hardcodear extensiones."""
    monkeypatch.setitem(lectores.LECTORES_LISTADO, ".csv", lambda _r: None)
    vista = armar()

    asyncio.run(boton(vista, TEXTO_BOTON_IMPORTAR).on_click())

    mocks["selector"].pick_files.assert_awaited_once_with(
        dialog_title="Importar lista de buena fe",
        file_type=ft.FilePickerFileType.CUSTOM,
        allowed_extensions=extensiones_listado(),
        allow_multiple=False,
    )
    assert "xlsx" in extensiones_listado()
    assert "pdf" in extensiones_listado()
    assert "csv" in extensiones_listado()
    assert por_clave(vista, PANEL_IMPORTACION).visible is False


def test_vista_previa_muestra_nuevos_existentes_ambiguos_y_ausentes_y_permite_descartar(armar, mocks):
    """AC2: muestra nuevos, existentes, ambiguos (candidatos + 'es otro jugador') y ausentes; Descartar no confirma."""
    mocks["selector"].pick_files = AsyncMock(return_value=_archivo_elegido(FIXTURE_EXCEL))
    mocks["importar"].preview.return_value = PreviewImportacionListaDTO(
        nombre_club="UNIVERSITARIO",
        id_club=7,
        id_competencia=10,
        id_categoria=2,
        creara_club=False,
        habilitara_categoria=True,
        creara_inscripcion=True,
        nuevos=(JugadorNuevoImportacionDTO(indice=0, nombre="Pedro", apellido="Gomez"),),
        existentes=(
            JugadorExistenteImportacionDTO(indice=1, jugador=MANU, ya_en_lista=True, requiere_revincular=False),
            JugadorExistenteImportacionDTO(indice=2, jugador=SCOLA, ya_en_lista=False, requiere_revincular=True),
        ),
        ambiguos=(
            JugadorAmbiguoImportacionDTO(
                indice=3,
                nombre_original="CAMPAZZO, FACUNDO",
                nombre="FACUNDO",
                apellido="CAMPAZZO",
                candidatos=(
                    CandidatoAmbiguoDTO(jugador=FACU, ya_en_lista=False, tiene_vinculo_vigente=True),
                    CandidatoAmbiguoDTO(
                        jugador=JugadorDTO(nombre_completo="Facundo Campazzo", id=99, anioNacimiento=2010),
                        ya_en_lista=False,
                        tiene_vinculo_vigente=False,
                    ),
                ),
            ),
        ),
        ausentes_en_archivo=(MANU,),
    )
    vista = armar()

    asyncio.run(boton(vista, TEXTO_BOTON_IMPORTAR).on_click())

    panel = por_clave(vista, PANEL_IMPORTACION)
    assert panel.visible is True
    contenido_panel = textos(panel)
    assert por_clave(vista, TABLA_LISTA_BUENA_FE) not in _visibles(vista)  # la vista previa reemplaza a las listas
    assert any("habilitará esta categoría" in t for t in contenido_panel)
    assert any("no en el archivo (1)" in t for t in contenido_panel)

    dd_amb = por_clave(vista, "ambiguo_3")
    assert isinstance(dd_amb, ft.Dropdown)
    claves_opciones = [o.key for o in dd_amb.options]
    assert claves_opciones == ["3", "99", OPCION_OTRO_JUGADOR]

    boton(vista, TEXTO_BOTON_DESCARTAR_IMPORTACION).on_click()
    assert panel.visible is False
    assert por_clave(vista, TABLA_LISTA_BUENA_FE) in _visibles(vista)
    mocks["importar"].confirmar.assert_not_called()


def test_confirmar_importacion_envia_resoluciones_de_ambiguos_y_refresca(armar, mocks):
    """AC2: resuelve un ambiguo con candidato y otro como 'es otro jugador', confirma y refresca la lista."""
    mocks["selector"].pick_files = AsyncMock(return_value=_archivo_elegido(FIXTURE_EXCEL))
    mocks["importar"].preview.return_value = PreviewImportacionListaDTO(
        nombre_club="Atenas",
        id_club=7,
        id_competencia=10,
        id_categoria=2,
        creara_club=False,
        habilitara_categoria=False,
        creara_inscripcion=False,
        nuevos=(),
        existentes=(),
        ambiguos=(
            JugadorAmbiguoImportacionDTO(
                indice=0,
                nombre_original="GINOBILI, MANU",
                nombre="MANU",
                apellido="GINOBILI",
                candidatos=(CandidatoAmbiguoDTO(jugador=MANU, ya_en_lista=False, tiene_vinculo_vigente=True),),
            ),
            JugadorAmbiguoImportacionDTO(
                indice=1,
                nombre_original="CAMPAZZO, FACUNDO",
                nombre="FACUNDO",
                apellido="CAMPAZZO",
                candidatos=(CandidatoAmbiguoDTO(jugador=FACU, ya_en_lista=False, tiene_vinculo_vigente=True),),
            ),
        ),
        ausentes_en_archivo=(),
    )
    mocks["importar"].confirmar.return_value = ResultadoImportacionListaDTO(
        id_club=7,
        nombre_club="Atenas",
        id_inscripcion=5,
        id_lista_buena_fe=8,
        club_creado=False,
        categoria_habilitada=False,
        inscripcion_creada=False,
        jugadores_creados=(FACU,),
        jugadores_revinculados=(),
        jugadores_agregados_a_lista=(MANU, FACU),
        jugadores_ya_en_lista=(),
        ausentes_en_archivo=(),
    )
    vista = armar()

    asyncio.run(boton(vista, TEXTO_BOTON_IMPORTAR).on_click())

    dd0 = por_clave(vista, "ambiguo_0")
    dd1 = por_clave(vista, "ambiguo_1")
    assert isinstance(dd0, ft.Dropdown) and isinstance(dd1, ft.Dropdown)
    dd0.value = "1"
    dd1.value = OPCION_OTRO_JUGADOR

    boton(vista, TEXTO_BOTON_CONFIRMAR_IMPORTACION).on_click()

    llamada = mocks["importar"].confirmar.call_args
    assert llamada.args[1] == 10
    assert llamada.args[2] == 2
    assert llamada.kwargs["resoluciones_ambiguos"] == {0: 1, 1: None}
    assert llamada.kwargs["id_club"] is None
    assert por_clave(vista, PANEL_IMPORTACION).visible is False
    assert any("Importación completada para Atenas: 2 agregados a la lista, 1 nuevos." in t for t in textos(vista))
    assert mocks["listar_lista"].ejecutar.call_count == 2


def test_repetido_en_el_archivo_se_muestra_y_se_puede_marcar_como_otro_jugador(armar, mocks):
    """F07: un nombre repetido aparece en la vista previa con una casilla; marcada, viaja a confirmar()."""
    mocks["selector"].pick_files = AsyncMock(return_value=_archivo_elegido(FIXTURE_EXCEL))
    mocks["importar"].preview.return_value = PreviewImportacionListaDTO(
        nombre_club="Atenas",
        id_club=7,
        id_competencia=10,
        id_categoria=2,
        creara_club=False,
        habilitara_categoria=False,
        creara_inscripcion=False,
        nuevos=(JugadorNuevoImportacionDTO(indice=0, nombre="TOMAS", apellido="INVENTADO"),),
        existentes=(),
        ambiguos=(),
        ausentes_en_archivo=(),
        repetidos=(JugadorRepetidoImportacionDTO(indice=3, indice_primero=0, nombre="TOMAS", apellido="INVENTADO"),),
    )
    vista = armar()

    asyncio.run(boton(vista, TEXTO_BOTON_IMPORTAR).on_click())

    assert "Repetidos en el archivo (1)" in textos(vista)
    casilla = por_clave(vista, "repetido_3")
    assert isinstance(casilla, ft.Checkbox)
    casilla.value = True

    boton(vista, TEXTO_BOTON_CONFIRMAR_IMPORTACION).on_click()

    assert mocks["importar"].confirmar.call_args.kwargs["repetidos_son_otros"] == [3]


def test_cambiar_club_destino_recalcula_preview_con_id_club_activo(armar, mocks):
    """Cambiar Club destino al club activo recalcula `preview()` pasando `id_club=club.idClub`."""
    mocks["selector"].pick_files = AsyncMock(return_value=_archivo_elegido(FIXTURE_EXCEL))
    mocks["importar"].preview.return_value = PreviewImportacionListaDTO(
        nombre_club="UNIVERSITARIO",
        id_club=None,
        id_competencia=10,
        id_categoria=2,
        creara_club=True,
        habilitara_categoria=False,
        creara_inscripcion=True,
        nuevos=(),
        existentes=(),
        ambiguos=(),
        ausentes_en_archivo=(),
    )
    vista = armar()
    asyncio.run(boton(vista, TEXTO_BOTON_IMPORTAR).on_click())

    dd_club = desplegable(vista, "Club destino")
    dd_club.value = "7"
    dd_club.on_select()

    assert mocks["importar"].preview.call_count == 2
    assert mocks["importar"].preview.call_args.kwargs["id_club"] == 7


def test_error_de_formato_se_muestra_en_pantalla_sin_traceback(armar, mocks, tmp_path):
    """AC3: un archivo invalido muestra que falto sin traceback y sin abrir la vista previa."""
    archivo_roto = tmp_path / "listado.txt"
    archivo_roto.write_text("hola", encoding="utf-8")
    mocks["selector"].pick_files = AsyncMock(return_value=_archivo_elegido(archivo_roto))
    vista = armar()

    asyncio.run(boton(vista, TEXTO_BOTON_IMPORTAR).on_click())

    errores = _errores_visibles(vista)
    assert any("Formato no soportado" in e for e in errores)
    assert por_clave(vista, PANEL_IMPORTACION).visible is False
    mocks["importar"].preview.assert_not_called()


def test_confirmar_con_ambiguo_sin_resolver_muestra_error_y_deja_panel_abierto(armar, mocks):
    """AC2 y AC3: si falta resolver un ambiguo, el error aparece en el panel sin cerrarlo."""
    mocks["selector"].pick_files = AsyncMock(return_value=_archivo_elegido(FIXTURE_EXCEL))
    mocks["importar"].preview.return_value = PreviewImportacionListaDTO(
        nombre_club="Atenas",
        id_club=7,
        id_competencia=10,
        id_categoria=2,
        creara_club=False,
        habilitara_categoria=False,
        creara_inscripcion=False,
        nuevos=(),
        existentes=(),
        ambiguos=(
            JugadorAmbiguoImportacionDTO(
                indice=0,
                nombre_original="GINOBILI, MANU",
                nombre="MANU",
                apellido="GINOBILI",
                candidatos=(CandidatoAmbiguoDTO(jugador=MANU, ya_en_lista=False, tiene_vinculo_vigente=True),),
            ),
        ),
        ausentes_en_archivo=(),
    )
    mocks["importar"].confirmar.side_effect = DatoInvalidoError("Hay 1 jugador(es) ambiguo(s) sin resolver.")
    vista = armar()

    asyncio.run(boton(vista, TEXTO_BOTON_IMPORTAR).on_click())
    boton(vista, TEXTO_BOTON_CONFIRMAR_IMPORTACION).on_click()

    assert por_clave(vista, PANEL_IMPORTACION).visible is True
    assert any("ambiguo(s) sin resolver" in e for e in _errores_visibles(vista))


def test_flujo_completo_sin_ventana_importar_fixture_resolver_ambiguo_y_reimportar(db_conexion_sin_seed, page):
    """Testing minimo US-213 sobre SQLite en memoria: importar fixture, resolver un ambiguo y volver a importar."""
    repo_club = SqliteClubRepositorio(db_conexion_sin_seed)
    repo_comp = SqliteCompetenciaRepositorio(db_conexion_sin_seed)
    repo_jug = SqliteJugadorRepositorio(db_conexion_sin_seed)

    club = CrearClubUseCase(repo_club, unidad_de_trabajo=UnidadDeTrabajoFalsa()).ejecutar(
        CrearClubDTO(nombre="UNIVERSITARIO"), idUsuario=None
    )
    cat = CrearCategoriaUseCase(repo_comp, unidad_de_trabajo=UnidadDeTrabajoFalsa()).ejecutar(
        CrearCategoriaDTO(nombre="U13")
    )
    comp = CrearCompetenciaUseCase(repo_comp, unidad_de_trabajo=UnidadDeTrabajoFalsa()).ejecutar(
        CrearCompetenciaDTO(nombre="Asociativo", anio=2026, idCategorias=[cat.idCategoria])
    )
    assert club is not None and cat is not None and comp is not None

    # Creamos dos homonimos con el primer nombre del fixture para forzar un ambiguo real.
    listado_fixture = lectores.leer_listado(FIXTURE_EXCEL)
    apellido_amb, _, nombre_amb = listado_fixture.nombres[0].partition(",")
    j1 = RegistrarJugadorUseCase(repo_jug, unidad_de_trabajo=UnidadDeTrabajoFalsa()).ejecutar(
        CrearJugadorDTO(nombre=nombre_amb.strip(), apellido=apellido_amb.strip(), anioNacimiento=2012)
    )
    j2 = RegistrarJugadorUseCase(repo_jug, unidad_de_trabajo=UnidadDeTrabajoFalsa()).ejecutar(
        CrearJugadorDTO(nombre=nombre_amb.strip(), apellido=apellido_amb.strip(), anioNacimiento=2013)
    )
    assert j1 is not None and j2 is not None
    vincular = VincularJugadorAClubUseCase(repo_jug, repo_club, unidad_de_trabajo=UnidadDeTrabajoFalsa())
    vincular.ejecutar(VincularJugadorClubDTO(idJugador=j1.id, idClub=club.idClub, fechaDesde="2025-01-01"))
    vincular.ejecutar(VincularJugadorClubDTO(idJugador=j2.id, idClub=club.idClub, fechaDesde="2025-01-01"))

    sesion_real = SessionManager(MagicMock(spec=SesionAlmacen))
    sesion_real.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="DT", email="dt@test.com"))
    sesion_real.set_active_club(club)

    selector = MagicMock(spec=ft.FilePicker)
    selector.pick_files = AsyncMock(return_value=_archivo_elegido(FIXTURE_EXCEL))
    agregar_uno = AgregarJugadorAListaBuenaFeUseCase(repo_comp, repo_jug, unidad_de_trabajo=UnidadDeTrabajoFalsa())

    vista = crear_lista_buena_fe_view(
        page,
        ListarInscripcionesClubUseCase(repo_comp),
        ListarCompetenciasUseCase(repo_comp),
        ListarCategoriasUseCase(repo_comp),
        ListarListaBuenaFeUseCase(repo_comp, repo_jug),
        ListarJugadoresClubUseCase(repo_jug),
        AgregarJugadoresAListaBuenaFeUseCase(agregar_uno),
        QuitarJugadorDeListaBuenaFeUseCase(repo_comp, unidad_de_trabajo=UnidadDeTrabajoFalsa()),
        VaciarListaBuenaFeUseCase(repo_comp, unidad_de_trabajo=UnidadDeTrabajoFalsa()),
        EliminarInscripcionUseCase(repo_comp, unidad_de_trabajo=UnidadDeTrabajoFalsa()),
        ImportarListaBuenaFeUseCase(repo_club, repo_comp, repo_jug, SqliteUnidadDeTrabajo(db_conexion_sin_seed)),
        sesion_real,
        selector_archivo=selector,
    )

    # 1. Primera importacion: aparece 1 ambiguo (indice 0), lo resolvemos eligiendo j1 y confirmamos.
    asyncio.run(boton(vista, TEXTO_BOTON_IMPORTAR).on_click())
    dd_amb = por_clave(vista, "ambiguo_0")
    assert isinstance(dd_amb, ft.Dropdown)
    dd_amb.value = str(j1.id)
    boton(vista, TEXTO_BOTON_CONFIRMAR_IMPORTACION).on_click()

    assert any("20 agregados a la lista, 19 nuevos" in t for t in textos(vista))
    inscripciones = repo_comp.obtener_inscripciones_por_club(club.idClub)
    assert len(inscripciones) == 1
    lista = repo_comp.obtener_lista_por_inscripcion(inscripciones[0].idInscripcion)
    assert lista is not None
    assert len(repo_comp.obtener_jugadores_lista(lista.idListaBuenaFe)) == 20

    # 2. Volver a importar el mismo fixture (eligiendo el mismo j1): no duplica jugadores ni filas.
    asyncio.run(boton(vista, TEXTO_BOTON_IMPORTAR).on_click())
    dd_amb_2 = por_clave(vista, "ambiguo_0")
    assert isinstance(dd_amb_2, ft.Dropdown)
    dd_amb_2.value = str(j1.id)
    boton(vista, TEXTO_BOTON_CONFIRMAR_IMPORTACION).on_click()

    assert any("0 agregados a la lista, 20 ya estaban" in t for t in textos(vista))
    assert len(repo_comp.obtener_jugadores_lista(lista.idListaBuenaFe)) == 20
    assert db_conexion_sin_seed.execute("SELECT COUNT(*) FROM jugador").fetchone()[0] == 21  # 2 homonimos + 19 nuevos


# ----------------------------------------------------------------------------- estados vacios (F16)


def test_sin_inscripciones_ofrece_ir_a_inscribirse(armar, mocks, page):
    mocks["listar_ins"].ejecutar.return_value = []

    tabla = por_clave(armar(), TABLA_LISTA_BUENA_FE)

    assert textos(tabla) == [SIN_INSCRIPCIONES]
    boton(tabla, "Ir a inscripciones").on_click()
    page.navigate.assert_called_once_with("/inscripciones")


def test_una_lista_vacia_ofrece_importar_el_archivo(armar, mocks):
    mocks["listar_lista"].ejecutar.return_value = []

    tabla = por_clave(armar(), TABLA_LISTA_BUENA_FE)

    assert textos(tabla) == [LISTA_VACIA]
    asyncio.run(boton(tabla, TEXTO_BOTON_IMPORTAR).on_click())
    mocks["selector"].pick_files.assert_called_once()
