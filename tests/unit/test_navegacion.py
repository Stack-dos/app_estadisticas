"""Tests de la navegacion de la GUI (US-105 a US-107): ruta protegida, guard de club activo y router."""

import logging
import sqlite3
from unittest.mock import MagicMock

import flet as ft
import pytest
from ayudantes_flet import boton, controles, textos

from aplicacion.casos_uso.agregar_jugador_lista import AgregarJugadorAListaBuenaFeUseCase
from aplicacion.casos_uso.agregar_jugadores_lista import AgregarJugadoresAListaBuenaFeUseCase
from aplicacion.casos_uso.buscar_jugadores_por_nombre import BuscarJugadoresPorNombreUseCase
from aplicacion.casos_uso.cambiar_categorias_competencia import CambiarCategoriasDeCompetenciaUseCase
from aplicacion.casos_uso.cambiar_club_activo import CambiarClubActivoUseCase
from aplicacion.casos_uso.cargar_partido import CargarPartidoUseCase
from aplicacion.casos_uso.crear_categoria import CrearCategoriaUseCase
from aplicacion.casos_uso.crear_club import CrearClubUseCase
from aplicacion.casos_uso.crear_competencia import CrearCompetenciaUseCase
from aplicacion.casos_uso.crear_jugador_en_club import CrearJugadorEnClubUseCase
from aplicacion.casos_uso.desvincular_jugador_club import DesvincularJugadorDeClubUseCase
from aplicacion.casos_uso.editar_jugador import EditarJugadorUseCase
from aplicacion.casos_uso.eliminar_categoria import EliminarCategoriaUseCase
from aplicacion.casos_uso.eliminar_club import EliminarClubUseCase
from aplicacion.casos_uso.eliminar_competencia import EliminarCompetenciaUseCase
from aplicacion.casos_uso.eliminar_inscripcion import EliminarInscripcionUseCase
from aplicacion.casos_uso.eliminar_jugador import EliminarJugadorUseCase
from aplicacion.casos_uso.eliminar_partido import EliminarPartidoUseCase
from aplicacion.casos_uso.fusionar_jugadores import FusionarJugadoresUseCase
from aplicacion.casos_uso.habilitar_categoria_competencia import HabilitarCategoriaEnCompetenciaUseCase
from aplicacion.casos_uso.importar_lista_buena_fe import ImportarListaBuenaFeUseCase
from aplicacion.casos_uso.importar_planilla_partido import ImportarPlanillaPartidoUseCase
from aplicacion.casos_uso.inscribir_club_competencia import InscribirClubEnCompetenciaUseCase
from aplicacion.casos_uso.listar_categorias import ListarCategoriasUseCase
from aplicacion.casos_uso.listar_categorias_competencia import ListarCategoriasDeCompetenciaUseCase
from aplicacion.casos_uso.listar_clubes import ListarClubesUseCase
from aplicacion.casos_uso.listar_clubes_rivales import ListarClubesRivalesUseCase
from aplicacion.casos_uso.listar_clubes_usr import ListarClubesUsuarioUseCase
from aplicacion.casos_uso.listar_competencias import ListarCompetenciasUseCase
from aplicacion.casos_uso.listar_inscripciones_club import ListarInscripcionesClubUseCase
from aplicacion.casos_uso.listar_jugador_club import ListarJugadoresClubUseCase
from aplicacion.casos_uso.listar_jugadores_duplicados import ListarJugadoresDuplicadosUseCase
from aplicacion.casos_uso.listar_jugadores_todos import ListarJugadoresTodosUseCase
from aplicacion.casos_uso.listar_lideres_club import ListarLideresClubUseCase
from aplicacion.casos_uso.listar_lista_buena_fe import ListarListaBuenaFeUseCase
from aplicacion.casos_uso.login_local import LoginLocalUseCase
from aplicacion.casos_uso.obtener_boxscore_partido import ObtenerBoxscorePartidoUseCase
from aplicacion.casos_uso.obtener_partido import ObtenerPartidoUseCase
from aplicacion.casos_uso.obtener_totales_partido import ObtenerTotalesPartidoUseCase
from aplicacion.casos_uso.partidos_por_club import ListarPartidosPorClubUseCase
from aplicacion.casos_uso.quitar_categoria_competencia import QuitarCategoriaDeCompetenciaUseCase
from aplicacion.casos_uso.quitar_jugador_lista import QuitarJugadorDeListaBuenaFeUseCase
from aplicacion.casos_uso.registrar_entrenador import RegistrarEntrenadorUseCase
from aplicacion.casos_uso.registrar_jugador import RegistrarJugadorUseCase
from aplicacion.casos_uso.renombrar_club import RenombrarClubUseCase
from aplicacion.casos_uso.vaciar_lista_buena_fe import VaciarListaBuenaFeUseCase
from aplicacion.casos_uso.vincular_jugador_club import VincularJugadorAClubUseCase
from aplicacion.dtos.auth_dto import UsuarioDTO
from aplicacion.dtos.club_dto import ClubDTO
from aplicacion.dtos.partido_dto import PartidoDTO
from aplicacion.servicios.sesion_almacen import SesionAlmacen
from aplicacion.servicios.session_manager import SessionManager
from infraestructura.ui.flet.app import (
    AVISO_REQUIERE_CLUB,
    RUTAS_CON_CLUB,
    RUTAS_INTERNAS,
    RUTAS_PUBLICAS,
    Dependencias,
    _main,
    requiere_club_activo,
    resolver_ruta,
    ruta_tras_cambiar_club,
    separar_ruta,
)
from infraestructura.ui.flet.errores import MENSAJE_ERROR_INESPERADO


@pytest.mark.parametrize("ruta", ["/login", "/registro"])
def test_sin_sesion_las_rutas_publicas_se_respetan(ruta):
    assert resolver_ruta(ruta, autenticado=False) == ruta


@pytest.mark.parametrize(
    "ruta",
    ["/", "/inicio", "/clubes", "/competencias", "/inscripciones", "/listas", "/jugadores", "/partidos", "/no-existe"],
)
def test_sin_sesion_cualquier_otra_ruta_va_al_login(ruta):
    assert resolver_ruta(ruta, autenticado=False) == "/login"


@pytest.mark.parametrize(
    "ruta",
    [
        "/inicio",
        "/clubes",
        "/competencias",
        "/inscripciones",
        "/listas",
        "/jugadores",
        "/partidos",
        "/partidos/cargar",
    ],
)
def test_con_sesion_y_club_las_rutas_internas_se_respetan(ruta):
    assert resolver_ruta(ruta, autenticado=True, tiene_club=True) == ruta


@pytest.mark.parametrize("ruta", sorted(RUTAS_CON_CLUB))
def test_con_sesion_y_sin_club_las_rutas_operativas_van_a_clubes(ruta):
    assert requiere_club_activo(ruta, tiene_club=False) == "/clubes"
    assert resolver_ruta(ruta, autenticado=True, tiene_club=False) == "/clubes"


@pytest.mark.parametrize("ruta", ["/inicio", "/clubes", "/partidos/importar"])
def test_con_sesion_y_sin_club_inicio_clubes_e_importar_se_respetan(ruta):
    assert resolver_ruta(ruta, autenticado=True, tiene_club=False) == ruta


@pytest.mark.parametrize("ruta", ["/", "/login", "/registro", "/no-existe"])
def test_con_sesion_cualquier_otra_ruta_va_al_inicio(ruta):
    assert resolver_ruta(ruta, autenticado=True) == "/inicio"


@pytest.mark.parametrize("tiene_club", [False, True])
@pytest.mark.parametrize("autenticado", [False, True])
@pytest.mark.parametrize(
    "ruta",
    [
        "/",
        "/login",
        "/registro",
        "/inicio",
        "/clubes",
        "/competencias",
        "/inscripciones",
        "/listas",
        "/jugadores",
        "/partidos",
        "/partidos/editar/5",
        "/partidos/editar",
        "/partidos/ver/5",
        "/guia",
        "/no-existe",
    ],
)
def test_el_destino_es_estable_y_no_hay_redirecciones_circulares(ruta, autenticado, tiene_club):
    destino = resolver_ruta(ruta, autenticado, tiene_club=tiene_club)

    assert resolver_ruta(destino, autenticado, tiene_club=tiene_club) == destino


def test_ninguna_ruta_es_publica_e_interna_a_la_vez():
    assert RUTAS_PUBLICAS.isdisjoint(RUTAS_INTERNAS)


# ----------------------------------------------------------------------------- router (_main) con una page falsa
# Flet no esta: se simula a mano lo que haria. `page.navigate` solo se registra; para "llegar" a la ruta
# el test cambia `page.route` y llama a `page.on_route_change()`, como haria Flet.


@pytest.fixture
def deps():
    return Dependencias(
        sesion=SessionManager(MagicMock(spec=SesionAlmacen)),
        registrar_uc=MagicMock(spec=RegistrarEntrenadorUseCase),
        login_uc=MagicMock(spec=LoginLocalUseCase),
        crear_club_uc=MagicMock(spec=CrearClubUseCase),
        listar_clubes_uc=MagicMock(spec=ListarClubesUsuarioUseCase, **{"ejecutar.return_value": []}),
        listar_clubes_todos_uc=MagicMock(spec=ListarClubesUseCase, **{"ejecutar.return_value": []}),
        cambiar_club_uc=MagicMock(spec=CambiarClubActivoUseCase),
        crear_competencia_uc=MagicMock(spec=CrearCompetenciaUseCase),
        listar_competencias_uc=MagicMock(spec=ListarCompetenciasUseCase, **{"ejecutar.return_value": []}),
        crear_categoria_uc=MagicMock(spec=CrearCategoriaUseCase),
        listar_categorias_uc=MagicMock(spec=ListarCategoriasUseCase, **{"ejecutar.return_value": []}),
        habilitar_categoria_uc=MagicMock(spec=HabilitarCategoriaEnCompetenciaUseCase),
        listar_categorias_comp_uc=MagicMock(spec=ListarCategoriasDeCompetenciaUseCase, **{"ejecutar.return_value": []}),
        quitar_categoria_uc=MagicMock(spec=QuitarCategoriaDeCompetenciaUseCase),
        cambiar_categorias_comp_uc=MagicMock(spec=CambiarCategoriasDeCompetenciaUseCase),
        eliminar_competencia_uc=MagicMock(spec=EliminarCompetenciaUseCase),
        eliminar_categoria_uc=MagicMock(spec=EliminarCategoriaUseCase),
        inscribir_club_uc=MagicMock(spec=InscribirClubEnCompetenciaUseCase),
        listar_inscripciones_uc=MagicMock(spec=ListarInscripcionesClubUseCase, **{"ejecutar.return_value": []}),
        eliminar_inscripcion_uc=MagicMock(spec=EliminarInscripcionUseCase),
        agregar_jugador_lista_uc=MagicMock(spec=AgregarJugadorAListaBuenaFeUseCase),
        agregar_jugadores_lista_uc=MagicMock(spec=AgregarJugadoresAListaBuenaFeUseCase),
        quitar_jugador_lista_uc=MagicMock(spec=QuitarJugadorDeListaBuenaFeUseCase),
        vaciar_lista_uc=MagicMock(spec=VaciarListaBuenaFeUseCase),
        importar_lista_uc=MagicMock(spec=ImportarListaBuenaFeUseCase),
        listar_lista_uc=MagicMock(spec=ListarListaBuenaFeUseCase, **{"ejecutar.return_value": []}),
        listar_jugadores_club_uc=MagicMock(spec=ListarJugadoresClubUseCase, **{"ejecutar.return_value": []}),
        registrar_jugador_uc=MagicMock(spec=RegistrarJugadorUseCase),
        vincular_jugador_uc=MagicMock(spec=VincularJugadorAClubUseCase),
        crear_jugador_en_club_uc=MagicMock(spec=CrearJugadorEnClubUseCase),
        desvincular_jugador_uc=MagicMock(spec=DesvincularJugadorDeClubUseCase),
        buscar_jugadores_uc=MagicMock(spec=BuscarJugadoresPorNombreUseCase, **{"ejecutar.return_value": []}),
        listar_jugadores_todos_uc=MagicMock(spec=ListarJugadoresTodosUseCase, **{"ejecutar.return_value": []}),
        editar_jugador_uc=MagicMock(spec=EditarJugadorUseCase),
        eliminar_jugador_uc=MagicMock(spec=EliminarJugadorUseCase),
        listar_jugadores_duplicados_uc=MagicMock(spec=ListarJugadoresDuplicadosUseCase),
        fusionar_jugadores_uc=MagicMock(spec=FusionarJugadoresUseCase),
        listar_partidos_uc=MagicMock(spec=ListarPartidosPorClubUseCase, **{"ejecutar.return_value": []}),
        obtener_boxscore_uc=MagicMock(spec=ObtenerBoxscorePartidoUseCase, **{"ejecutar.return_value": []}),
        obtener_totales_uc=MagicMock(spec=ObtenerTotalesPartidoUseCase, **{"ejecutar.return_value": []}),
        listar_lideres_uc=MagicMock(spec=ListarLideresClubUseCase, **{"ejecutar.return_value": []}),
        cargar_partido_uc=MagicMock(spec=CargarPartidoUseCase),
        importar_planilla_uc=MagicMock(spec=ImportarPlanillaPartidoUseCase),
        obtener_partido_uc=MagicMock(spec=ObtenerPartidoUseCase, **{"ejecutar.return_value": None}),
        eliminar_partido_uc=MagicMock(spec=EliminarPartidoUseCase),
        listar_clubes_rivales_uc=MagicMock(spec=ListarClubesRivalesUseCase, **{"ejecutar.return_value": []}),
        renombrar_club_uc=MagicMock(spec=RenombrarClubUseCase),
        eliminar_club_uc=MagicMock(spec=EliminarClubUseCase),
    )


@pytest.fixture
def page():
    page = MagicMock(spec=ft.Page)
    page.route = "/"
    page.views = []
    page.window = MagicMock()  # aplicar_tema (US-111) fija el tamaño; spec=ft.Page no trae `window`
    return page


def test_al_arrancar_en_la_raiz_redirige_al_login(page, deps):
    _main(page, deps)

    page.navigate.assert_called_once_with("/login")
    assert page.views == []  # todavia no dibujo nada: espera a que Flet confirme la ruta nueva


def test_al_llegar_a_una_ruta_permitida_dibuja_su_pantalla(page, deps):
    _main(page, deps)
    page.route = "/login"

    page.on_route_change()

    assert [v.route for v in page.views] == ["/login"]
    page.update.assert_called()


def test_sin_sesion_inicio_redirige_al_login_sin_dibujar(page, deps):
    _main(page, deps)
    page.navigate.reset_mock()
    page.route = "/inicio"

    page.on_route_change()

    page.navigate.assert_called_once_with("/login")
    assert page.views == []


def test_con_sesion_inicio_dibuja_la_pantalla_principal(page, deps):
    deps.sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    _main(page, deps)
    page.route = "/inicio"

    page.on_route_change()

    assert [v.route for v in page.views] == ["/inicio"]


def test_cada_navegacion_reemplaza_la_pantalla_anterior(page, deps):
    _main(page, deps)
    page.route = "/login"
    page.on_route_change()
    page.route = "/registro"

    page.on_route_change()

    assert [v.route for v in page.views] == ["/registro"]


def test_con_sesion_clubes_dibuja_la_pantalla_de_clubes(page, deps):
    deps.sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    _main(page, deps)
    page.route = "/clubes"

    page.on_route_change()

    assert [v.route for v in page.views] == ["/clubes"]


@pytest.mark.parametrize("ruta", sorted(RUTAS_CON_CLUB))
def test_sin_club_activo_redirige_a_clubes_con_aviso(page, deps, ruta):
    deps.sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    _main(page, deps)
    page.navigate.reset_mock()

    page.route = ruta
    page.on_route_change()
    page.navigate.assert_called_once_with("/clubes")

    page.route = "/clubes"
    page.on_route_change()
    assert AVISO_REQUIERE_CLUB in textos(page.views[0])

    # El aviso se muestra una sola vez: una navegacion normal posterior a /clubes no lo repite
    page.on_route_change()
    assert AVISO_REQUIERE_CLUB not in textos(page.views[0])


@pytest.mark.parametrize("ruta", sorted(RUTAS_CON_CLUB))
def test_con_club_activo_dibuja_las_pantallas_de_torneos(page, deps, ruta):
    deps.sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    deps.sesion.set_active_club(ClubDTO(idClub=7, nombre="Atenas"))
    _main(page, deps)

    page.route = ruta
    page.on_route_change()

    assert [v.route for v in page.views] == [ruta]


# ----------------------------------------------------------------------------- rutas con id y guia (US-114)


@pytest.mark.parametrize(
    ("ruta", "esperado"),
    [
        ("/partidos/editar/5", ("/partidos/editar", 5)),
        ("/partidos/editar/abc", ("/partidos/editar/abc", None)),
        ("/partidos/editar", ("/partidos/editar", None)),
        ("/partidos/ver/12", ("/partidos/ver", 12)),
        ("/jugadores/5", ("/jugadores/5", None)),  # solo las rutas de RUTAS_CON_ID llevan id
    ],
)
def test_separar_ruta(ruta, esperado):
    assert separar_ruta(ruta) == esperado


def test_editar_partido_es_interna_y_pide_club_activo():
    assert resolver_ruta("/partidos/editar/5", autenticado=True, tiene_club=True) == "/partidos/editar/5"
    assert resolver_ruta("/partidos/editar/5", autenticado=True, tiene_club=False) == "/clubes"
    assert resolver_ruta("/partidos/editar/5", autenticado=False) == "/login"
    assert resolver_ruta("/partidos/editar", autenticado=True) == "/inicio"  # sin id no es una ruta


def test_el_detalle_de_partido_es_interno_y_pide_club_activo():
    assert resolver_ruta("/partidos/ver/5", autenticado=True, tiene_club=True) == "/partidos/ver/5"
    assert resolver_ruta("/partidos/ver/5", autenticado=True, tiene_club=False) == "/clubes"


@pytest.mark.parametrize("autenticado", [False, True])
def test_la_guia_se_abre_con_o_sin_sesion(autenticado):
    assert resolver_ruta("/guia", autenticado=autenticado, tiene_club=False) == "/guia"


def test_la_ruta_de_editar_dibuja_la_carga_con_ese_partido(page, deps):
    deps.sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    deps.sesion.set_active_club(ClubDTO(idClub=7, nombre="Atenas"))
    deps.obtener_partido_uc.ejecutar.return_value = PartidoDTO(
        fecha="2026-08-01", idCompetencia=10, idCategoria=1, idClubLocal=7, idClubVisitante=8, idPartido=5
    )
    _main(page, deps)

    page.route = "/partidos/editar/5"
    page.on_route_change()

    deps.obtener_partido_uc.ejecutar.assert_called_once_with(5)
    assert [v.route for v in page.views] == ["/partidos/editar/5"]


def test_la_ruta_de_detalle_dibuja_ese_partido(page, deps):
    deps.sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    deps.sesion.set_active_club(ClubDTO(idClub=7, nombre="Atenas"))
    _main(page, deps)

    page.route = "/partidos/ver/5"
    page.on_route_change()

    deps.listar_partidos_uc.ejecutar.assert_called_with(None)  # el detalle busca entre los de todos los clubes (US-232)
    assert [v.route for v in page.views] == ["/partidos/ver/5"]


@pytest.mark.parametrize("con_sesion", [False, True])
def test_la_guia_dibuja_el_manual(page, deps, con_sesion):
    if con_sesion:
        deps.sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    _main(page, deps)

    page.route = "/guia"
    page.on_route_change()

    vista = page.views[0]
    assert vista.route == "/guia"
    assert any(isinstance(c, ft.Markdown) and "Cómo se usa" in c.value for c in controles(vista))


def test_la_busqueda_de_version_nueva_arranca_despues_de_dibujar_la_primera_pantalla(page, deps):
    orden = []
    page.navigate.side_effect = lambda ruta: orden.append("dibujar")

    _main(page, deps, aviso_version=lambda p: orden.append("aviso"))

    assert orden == ["dibujar", "aviso"]


# ----------------------------------------------------------------------------- vista de error (F04)


@pytest.fixture
def con_club(deps):
    deps.sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    deps.sesion.set_active_club(ClubDTO(idClub=7, nombre="Atenas"))
    return deps


def test_si_una_pantalla_falla_al_armarse_se_muestra_la_vista_de_error(page, con_club, caplog):
    con_club.listar_partidos_uc.ejecutar.side_effect = sqlite3.OperationalError("database is locked")
    _main(page, con_club)

    page.route = "/partidos/ver/5"
    with caplog.at_level(logging.ERROR):
        page.on_route_change()

    vista = page.views[0]
    assert vista.route == "/partidos/ver/5"
    assert "No se pudo abrir esta pantalla" in textos(vista)
    assert MENSAJE_ERROR_INESPERADO in textos(vista)
    assert any(rec.exc_info is not None for rec in caplog.records if rec.levelno == logging.ERROR)


def test_volver_a_inicio_desde_la_vista_de_error_navega_a_inicio(page, con_club):
    con_club.listar_partidos_uc.ejecutar.side_effect = sqlite3.OperationalError("database is locked")
    _main(page, con_club)
    page.route = "/partidos/ver/5"
    page.on_route_change()
    page.navigate.reset_mock()

    boton(page.views[0], "Volver a Inicio").on_click()

    page.navigate.assert_called_once_with("/inicio")


def test_si_falla_inicio_volver_a_inicio_la_vuelve_a_dibujar(page, con_club):
    # Navegar a la ruta en la que ya se esta puede no disparar on_route_change: se redibuja a mano
    con_club.listar_partidos_uc.ejecutar.side_effect = [sqlite3.OperationalError("database is locked"), []]
    _main(page, con_club)
    page.route = "/inicio"
    page.on_route_change()
    page.navigate.reset_mock()

    boton(page.views[0], "Volver a Inicio").on_click()

    page.navigate.assert_not_called()
    assert "No se pudo abrir esta pantalla" not in textos(page.views[0])


@pytest.mark.parametrize(
    ("ruta", "esperado"),
    [("/jugadores", "/jugadores"), ("/partidos/ver/5", "/partidos"), ("/partidos/editar/5", "/partidos")],
)
def test_al_cambiar_de_club_se_queda_en_la_pantalla_salvo_la_de_un_partido(ruta, esperado):
    assert ruta_tras_cambiar_club(ruta) == esperado


def _elegir_en_la_barra(page: MagicMock, nombre: str) -> None:
    menu = next(c for c in page.views[0].appbar.title.controls if isinstance(c, ft.PopupMenuButton))
    next(i for i in menu.items if i.content == nombre).on_click()


def test_cambiar_de_club_desde_la_barra_lo_activa_y_redibuja_la_misma_pantalla(page, con_club):
    cordoba = ClubDTO(idClub=9, nombre="Córdoba")
    con_club.listar_clubes_uc.ejecutar.return_value = [ClubDTO(idClub=7, nombre="Atenas"), cordoba]
    con_club.cambiar_club_uc.ejecutar.return_value = cordoba
    _main(page, con_club)
    page.route = "/jugadores"
    page.on_route_change()
    page.navigate.reset_mock()

    _elegir_en_la_barra(page, "Córdoba")

    con_club.cambiar_club_uc.ejecutar.assert_called_once_with(1, 9)
    assert con_club.sesion.club_activo() == cordoba
    page.navigate.assert_not_called()
    assert page.views[0].route == "/jugadores"
    assert page.views[0].appbar.title.controls[1].content.controls[0].value == "Córdoba"


def test_cambiar_de_club_desde_un_partido_vuelve_a_la_lista_de_partidos(page, con_club):
    cordoba = ClubDTO(idClub=9, nombre="Córdoba")
    con_club.listar_clubes_uc.ejecutar.return_value = [ClubDTO(idClub=7, nombre="Atenas"), cordoba]
    con_club.cambiar_club_uc.ejecutar.return_value = cordoba
    _main(page, con_club)
    page.route = "/partidos"
    page.on_route_change()
    page.route = "/partidos/editar/5"
    page.navigate.reset_mock()

    _elegir_en_la_barra(page, "Córdoba")

    page.navigate.assert_called_once_with("/partidos")
