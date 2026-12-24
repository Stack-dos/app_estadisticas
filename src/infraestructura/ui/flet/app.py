"""Punto de entrada de la GUI de escritorio (Flet). Composition root de la interfaz (US-105 a US-107).

Es el unico lugar que conoce las clases concretas (SQLite, PBKDF2): arma los casos de uso y se los
pasa a las pantallas, que solo dependen de casos de uso y DTOs.
"""

import os
import sqlite3
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import flet as ft

import config.rutas as r
from aplicacion.casos_uso.agregar_jugador_lista import AgregarJugadorAListaBuenaFeUseCase
from aplicacion.casos_uso.agregar_jugadores_lista import AgregarJugadoresAListaBuenaFeUseCase
from aplicacion.casos_uso.buscar_actualizacion import BuscarActualizacionUseCase
from aplicacion.casos_uso.buscar_jugadores_por_nombre import BuscarJugadoresPorNombreUseCase
from aplicacion.casos_uso.cambiar_club_activo import CambiarClubActivoUseCase
from aplicacion.casos_uso.cargar_partido import CargarPartidoUseCase
from aplicacion.casos_uso.crear_categoria import CrearCategoriaUseCase
from aplicacion.casos_uso.crear_club import CrearClubUseCase
from aplicacion.casos_uso.crear_competencia import CrearCompetenciaUseCase
from aplicacion.casos_uso.desvincular_jugador_club import DesvincularJugadorDeClubUseCase
from aplicacion.casos_uso.editar_jugador import EditarJugadorUseCase
from aplicacion.casos_uso.eliminar_categoria import EliminarCategoriaUseCase
from aplicacion.casos_uso.eliminar_club import EliminarClubUseCase
from aplicacion.casos_uso.eliminar_competencia import EliminarCompetenciaUseCase
from aplicacion.casos_uso.eliminar_inscripcion import EliminarInscripcionUseCase
from aplicacion.casos_uso.eliminar_jugador import EliminarJugadorUseCase
from aplicacion.casos_uso.eliminar_partido import EliminarPartidoUseCase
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
from aplicacion.casos_uso.listar_jugadores_todos import ListarJugadoresTodosUseCase
from aplicacion.casos_uso.listar_lideres_club import ListarLideresClubUseCase
from aplicacion.casos_uso.listar_lista_buena_fe import ListarListaBuenaFeUseCase
from aplicacion.casos_uso.login_local import LoginLocalUseCase
from aplicacion.casos_uso.obtener_boxscore_partido import ObtenerBoxscorePartidoUseCase
from aplicacion.casos_uso.obtener_partido import ObtenerPartidoUseCase
from aplicacion.casos_uso.obtener_totales_partido import ObtenerTotalesPartidoUseCase
from aplicacion.casos_uso.omitir_version import OmitirVersionUseCase
from aplicacion.casos_uso.partidos_por_club import ListarPartidosPorClubUseCase
from aplicacion.casos_uso.quitar_categoria_competencia import QuitarCategoriaDeCompetenciaUseCase
from aplicacion.casos_uso.quitar_jugador_lista import QuitarJugadorDeListaBuenaFeUseCase
from aplicacion.casos_uso.registrar_entrenador import RegistrarEntrenadorUseCase
from aplicacion.casos_uso.registrar_jugador import RegistrarJugadorUseCase
from aplicacion.casos_uso.renombrar_club import RenombrarClubUseCase
from aplicacion.casos_uso.restaurar_sesion import RestaurarSesionUseCase
from aplicacion.casos_uso.vaciar_lista_buena_fe import VaciarListaBuenaFeUseCase
from aplicacion.casos_uso.vincular_jugador_club import VincularJugadorAClubUseCase
from aplicacion.servicios.sesion_almacen import SesionAlmacen
from aplicacion.servicios.session_manager import SessionManager
from config.version import VERSION
from dominio.servicios.password_hasher import PasswordHasher
from infraestructura.github_releases_fuente import GithubReleasesFuente
from infraestructura.logger import get_logger
from infraestructura.observabilidad import nueva_accion
from infraestructura.persistencia.database_manager import SQLiteManager
from infraestructura.persistencia.json_estado_aviso_almacen import JsonEstadoAvisoAlmacen
from infraestructura.persistencia.json_sesion_almacen import JsonSesionAlmacen
from infraestructura.persistencia.migraciones import MigracionError
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.repositorios.sqlite_club_repositorio import SqliteClubRepositorio
from infraestructura.repositorios.sqlite_competencia_repositorio import SqliteCompetenciaRepositorio
from infraestructura.repositorios.sqlite_jugador_repositorio import SqliteJugadorRepositorio
from infraestructura.repositorios.sqlite_partido_repositorio import SqlitePartidoRepositorio
from infraestructura.repositorios.sqlite_usuario_repositorio import SqliteUsuarioRepositorio
from infraestructura.security.password_hasher import Pbkdf2PasswordHasher
from infraestructura.ui.flet.barra_superior import crear_barra_superior
from infraestructura.ui.flet.components.aviso_version import buscar_version_en_segundo_plano
from infraestructura.ui.flet.errores import registrar_error
from infraestructura.ui.flet.estilo import aplicar_tema
from infraestructura.ui.flet.screens.carga_partido_screen import crear_carga_partido_view
from infraestructura.ui.flet.screens.categorias_screen import crear_categorias_view
from infraestructura.ui.flet.screens.clubes_screen import crear_clubes_view
from infraestructura.ui.flet.screens.competencias_screen import crear_competencias_view
from infraestructura.ui.flet.screens.detalle_partido_screen import crear_detalle_partido_view
from infraestructura.ui.flet.screens.guia_screen import crear_guia_view
from infraestructura.ui.flet.screens.import_screen import crear_import_view
from infraestructura.ui.flet.screens.inicio_screen import crear_inicio_view
from infraestructura.ui.flet.screens.inscripciones_screen import crear_inscripciones_view
from infraestructura.ui.flet.screens.jugadores_screen import crear_jugadores_view
from infraestructura.ui.flet.screens.lista_buena_fe_screen import crear_lista_buena_fe_view
from infraestructura.ui.flet.screens.login_screen import crear_login_view
from infraestructura.ui.flet.screens.partidos_screen import crear_partidos_view
from infraestructura.ui.flet.screens.registro_screen import crear_registro_view

logger = get_logger(__name__)

RUTA_LOGIN = "/login"
RUTA_REGISTRO = "/registro"
RUTA_INICIO = "/inicio"
RUTA_CLUBES = "/clubes"
RUTA_COMPETENCIAS = "/competencias"
RUTA_CATEGORIAS = "/categorias"
RUTA_INSCRIPCIONES = "/inscripciones"
RUTA_LISTAS = "/listas"
RUTA_JUGADORES = "/jugadores"
RUTA_PARTIDOS = "/partidos"
RUTA_CARGAR_PARTIDO = "/partidos/cargar"
RUTA_EDITAR_PARTIDO = "/partidos/editar"  # lleva el id al final: "/partidos/editar/5"
RUTA_DETALLE_PARTIDO = "/partidos/ver"  # lleva el id al final: "/partidos/ver/5"
RUTA_IMPORTAR_PLANILLA = "/partidos/importar"  # sin club activo: la planilla puede ser de dos clubes ajenos
RUTA_GUIA = "/guia"  # se puede abrir con o sin sesion
RUTAS_PUBLICAS = {RUTA_LOGIN, RUTA_REGISTRO}
RUTAS_CON_CLUB = {
    RUTA_COMPETENCIAS,
    RUTA_CATEGORIAS,
    RUTA_INSCRIPCIONES,
    RUTA_LISTAS,
    RUTA_JUGADORES,
    RUTA_PARTIDOS,
    RUTA_CARGAR_PARTIDO,
}
RUTAS_INTERNAS = {RUTA_INICIO, RUTA_CLUBES, RUTA_IMPORTAR_PLANILLA, *RUTAS_CON_CLUB}
RUTAS_CON_ID = {RUTA_EDITAR_PARTIDO, RUTA_DETALLE_PARTIDO}  # internas, con club activo y con un id al final
AVISO_REQUIERE_CLUB = "Elegí o creá un club activo para trabajar en esa sección."
# Con STATSPRO_SIN_AVISO_VERSION=1 la app no consulta GitHub al arrancar (privacidad; RUNBOOK)
VAR_SIN_AVISO_VERSION = "STATSPRO_SIN_AVISO_VERSION"


@dataclass
class Dependencias:
    """Lo que usan las pantallas: la sesion y los casos de uso (nunca repositorios ni la conexion).

    Solo la tabla de rutas la recibe entera; cada pantalla recibe unicamente los campos que usa.
    """

    sesion: SessionManager
    registrar_uc: RegistrarEntrenadorUseCase
    login_uc: LoginLocalUseCase
    crear_club_uc: CrearClubUseCase
    listar_clubes_uc: ListarClubesUsuarioUseCase
    listar_clubes_todos_uc: ListarClubesUseCase
    cambiar_club_uc: CambiarClubActivoUseCase
    crear_competencia_uc: CrearCompetenciaUseCase
    listar_competencias_uc: ListarCompetenciasUseCase
    crear_categoria_uc: CrearCategoriaUseCase
    listar_categorias_uc: ListarCategoriasUseCase
    habilitar_categoria_uc: HabilitarCategoriaEnCompetenciaUseCase
    listar_categorias_comp_uc: ListarCategoriasDeCompetenciaUseCase
    quitar_categoria_uc: QuitarCategoriaDeCompetenciaUseCase
    eliminar_competencia_uc: EliminarCompetenciaUseCase
    eliminar_categoria_uc: EliminarCategoriaUseCase
    inscribir_club_uc: InscribirClubEnCompetenciaUseCase
    listar_inscripciones_uc: ListarInscripcionesClubUseCase
    eliminar_inscripcion_uc: EliminarInscripcionUseCase
    agregar_jugador_lista_uc: AgregarJugadorAListaBuenaFeUseCase
    agregar_jugadores_lista_uc: AgregarJugadoresAListaBuenaFeUseCase
    quitar_jugador_lista_uc: QuitarJugadorDeListaBuenaFeUseCase
    vaciar_lista_uc: VaciarListaBuenaFeUseCase
    importar_lista_uc: ImportarListaBuenaFeUseCase
    listar_lista_uc: ListarListaBuenaFeUseCase
    listar_jugadores_club_uc: ListarJugadoresClubUseCase
    registrar_jugador_uc: RegistrarJugadorUseCase
    vincular_jugador_uc: VincularJugadorAClubUseCase
    desvincular_jugador_uc: DesvincularJugadorDeClubUseCase
    buscar_jugadores_uc: BuscarJugadoresPorNombreUseCase
    listar_jugadores_todos_uc: ListarJugadoresTodosUseCase
    editar_jugador_uc: EditarJugadorUseCase
    eliminar_jugador_uc: EliminarJugadorUseCase
    listar_partidos_uc: ListarPartidosPorClubUseCase
    obtener_boxscore_uc: ObtenerBoxscorePartidoUseCase
    obtener_totales_uc: ObtenerTotalesPartidoUseCase
    listar_lideres_uc: ListarLideresClubUseCase
    cargar_partido_uc: CargarPartidoUseCase
    importar_planilla_uc: ImportarPlanillaPartidoUseCase
    obtener_partido_uc: ObtenerPartidoUseCase
    eliminar_partido_uc: EliminarPartidoUseCase
    listar_clubes_rivales_uc: ListarClubesRivalesUseCase
    renombrar_club_uc: RenombrarClubUseCase
    eliminar_club_uc: EliminarClubUseCase


def construir_dependencias(
    conexion: sqlite3.Connection, hasher: PasswordHasher, almacen: SesionAlmacen
) -> Dependencias:
    """
    Arma repositorios y casos de uso sobre una conexion ya abierta, y restaura la sesion recordada.

    Devuelve la app "tal como arranca": si habia una sesion recordada y sigue siendo valida, ya viene
    abierta (y el router manda directo a "/inicio"). Esta separado de `ejecutar()` para poder testear
    el cableado con una DB `:memory:`, sin ventana; llamarla dos veces con la misma base y el mismo
    archivo simula cerrar y reabrir la app.

    Args:
        conexion (sqlite3.Connection): Conexion abierta y con el esquema inicializado.
        hasher (PasswordHasher): Hasher de contraseñas (en los tests, uno con pocas iteraciones).
        almacen (SesionAlmacen): Donde se guarda la sesion recordada (en los tests, un archivo temporal).

    Returns:
        Dependencias: La sesion (restaurada o vacia) y los casos de uso listos para usar.
    """
    repo_usuario = SqliteUsuarioRepositorio(conexion)
    repo_club = SqliteClubRepositorio(conexion)
    repo_competencia = SqliteCompetenciaRepositorio(conexion)
    repo_jugador = SqliteJugadorRepositorio(conexion)
    repo_partido = SqlitePartidoRepositorio(conexion)
    unidad_de_trabajo = SqliteUnidadDeTrabajo(conexion)
    sesion = SessionManager(almacen)
    cambiar_club_uc = CambiarClubActivoUseCase(repo_club)
    agregar_jugador_lista_uc = AgregarJugadorAListaBuenaFeUseCase(
        repo_competencia, repo_jugador, unidad_de_trabajo=unidad_de_trabajo
    )
    importar_lista_uc = ImportarListaBuenaFeUseCase(repo_club, repo_competencia, repo_jugador, unidad_de_trabajo)
    cargar_partido_uc = CargarPartidoUseCase(repo_partido, repo_competencia, repo_jugador, repo_club, unidad_de_trabajo)
    # RestaurarSesionUseCase no va en Dependencias: lo usa el arranque, no una pantalla.
    RestaurarSesionUseCase(almacen, repo_usuario, cambiar_club_uc, sesion).ejecutar()
    return Dependencias(
        sesion=sesion,
        registrar_uc=RegistrarEntrenadorUseCase(repo_usuario, hasher, unidad_de_trabajo=unidad_de_trabajo),
        login_uc=LoginLocalUseCase(repo_usuario, hasher),
        crear_club_uc=CrearClubUseCase(repo_club, unidad_de_trabajo=unidad_de_trabajo),
        listar_clubes_uc=ListarClubesUsuarioUseCase(repo_club),
        listar_clubes_todos_uc=ListarClubesUseCase(repo_club),
        cambiar_club_uc=cambiar_club_uc,
        crear_competencia_uc=CrearCompetenciaUseCase(repo_competencia, unidad_de_trabajo=unidad_de_trabajo),
        listar_competencias_uc=ListarCompetenciasUseCase(repo_competencia),
        crear_categoria_uc=CrearCategoriaUseCase(repo_competencia, unidad_de_trabajo=unidad_de_trabajo),
        listar_categorias_uc=ListarCategoriasUseCase(repo_competencia),
        habilitar_categoria_uc=HabilitarCategoriaEnCompetenciaUseCase(
            repo_competencia, unidad_de_trabajo=unidad_de_trabajo
        ),
        listar_categorias_comp_uc=ListarCategoriasDeCompetenciaUseCase(repo_competencia),
        quitar_categoria_uc=QuitarCategoriaDeCompetenciaUseCase(repo_competencia, unidad_de_trabajo=unidad_de_trabajo),
        eliminar_competencia_uc=EliminarCompetenciaUseCase(repo_competencia, unidad_de_trabajo=unidad_de_trabajo),
        eliminar_categoria_uc=EliminarCategoriaUseCase(repo_competencia, unidad_de_trabajo=unidad_de_trabajo),
        inscribir_club_uc=InscribirClubEnCompetenciaUseCase(
            repo_competencia, repo_club, unidad_de_trabajo=unidad_de_trabajo
        ),
        listar_inscripciones_uc=ListarInscripcionesClubUseCase(repo_competencia),
        eliminar_inscripcion_uc=EliminarInscripcionUseCase(repo_competencia, unidad_de_trabajo=unidad_de_trabajo),
        agregar_jugador_lista_uc=agregar_jugador_lista_uc,
        agregar_jugadores_lista_uc=AgregarJugadoresAListaBuenaFeUseCase(agregar_jugador_lista_uc),
        quitar_jugador_lista_uc=QuitarJugadorDeListaBuenaFeUseCase(
            repo_competencia, unidad_de_trabajo=unidad_de_trabajo
        ),
        vaciar_lista_uc=VaciarListaBuenaFeUseCase(repo_competencia, unidad_de_trabajo=unidad_de_trabajo),
        importar_lista_uc=importar_lista_uc,
        listar_lista_uc=ListarListaBuenaFeUseCase(repo_competencia, repo_jugador),
        listar_jugadores_club_uc=ListarJugadoresClubUseCase(repo_jugador),
        registrar_jugador_uc=RegistrarJugadorUseCase(repo_jugador, unidad_de_trabajo=unidad_de_trabajo),
        vincular_jugador_uc=VincularJugadorAClubUseCase(repo_jugador, repo_club, unidad_de_trabajo=unidad_de_trabajo),
        desvincular_jugador_uc=DesvincularJugadorDeClubUseCase(repo_jugador, unidad_de_trabajo=unidad_de_trabajo),
        buscar_jugadores_uc=BuscarJugadoresPorNombreUseCase(repo_jugador),
        listar_jugadores_todos_uc=ListarJugadoresTodosUseCase(repo_jugador),
        editar_jugador_uc=EditarJugadorUseCase(repo_jugador, unidad_de_trabajo=unidad_de_trabajo),
        eliminar_jugador_uc=EliminarJugadorUseCase(repo_jugador, unidad_de_trabajo=unidad_de_trabajo),
        listar_partidos_uc=ListarPartidosPorClubUseCase(repo_partido),
        obtener_boxscore_uc=ObtenerBoxscorePartidoUseCase(repo_partido),
        obtener_totales_uc=ObtenerTotalesPartidoUseCase(repo_partido),
        listar_lideres_uc=ListarLideresClubUseCase(repo_partido),
        cargar_partido_uc=cargar_partido_uc,
        importar_planilla_uc=ImportarPlanillaPartidoUseCase(
            importar_lista_uc, cargar_partido_uc, repo_partido, unidad_de_trabajo
        ),
        obtener_partido_uc=ObtenerPartidoUseCase(repo_partido),
        eliminar_partido_uc=EliminarPartidoUseCase(repo_partido, unidad_de_trabajo=unidad_de_trabajo),
        listar_clubes_rivales_uc=ListarClubesRivalesUseCase(repo_club),
        renombrar_club_uc=RenombrarClubUseCase(repo_club, unidad_de_trabajo=unidad_de_trabajo),
        eliminar_club_uc=EliminarClubUseCase(repo_club, unidad_de_trabajo=unidad_de_trabajo),
    )


def separar_ruta(ruta: str) -> tuple[str, int | None]:
    """
    Separa el id del final de una ruta con parametro: "/partidos/editar/5" -> ("/partidos/editar", 5).

    Args:
        ruta (str): Ruta pedida.

    Returns:
        tuple[str, int | None]: La ruta base y el id; la ruta tal cual y None si no es una ruta con id.
    """
    base, _, ultimo = ruta.rpartition("/")
    if base in RUTAS_CON_ID and ultimo.isdigit():
        return base, int(ultimo)
    return ruta, None


def requiere_club_activo(ruta: str, tiene_club: bool) -> str:
    """
    Guard de rutas operativas (US-107): si la ruta necesita club activo y no hay ninguno, manda a "/clubes".

    Args:
        ruta (str): Ruta interna ya validada.
        tiene_club (bool): Si la sesion tiene un club activo elegido.

    Returns:
        str: La misma ruta si puede entrar, o "/clubes" si falta elegir club.
    """
    base, _ = separar_ruta(ruta)
    if (base in RUTAS_CON_CLUB or base in RUTAS_CON_ID) and not tiene_club:
        return RUTA_CLUBES
    return ruta


def resolver_ruta(ruta: str, autenticado: bool, tiene_club: bool = True) -> str:
    """
    Ruta protegida: decide a que ruta hay que ir. Funcion pura, se testea sin ventana.

    Sin sesion solo se puede estar en las rutas publicas; con sesion, en las internas (un usuario
    logueado no vuelve a ver el login). Las rutas operativas sin club activo pasan por `requiere_club_activo`.
    Una ruta desconocida va a la pantalla de entrada de cada caso. La guia ("/guia") se abre siempre.

    Args:
        ruta (str): Ruta pedida (`page.route`).
        autenticado (bool): Si hay sesion iniciada.
        tiene_club (bool): Si hay club activo elegido.

    Returns:
        str: La ruta a la que hay que ir (la misma si se puede entrar).
    """
    if ruta == RUTA_GUIA:
        return ruta
    if autenticado:
        _, id_ruta = separar_ruta(ruta)
        destino = ruta if ruta in RUTAS_INTERNAS or id_ruta is not None else RUTA_INICIO
        return requiere_club_activo(destino, tiene_club)
    return ruta if ruta in RUTAS_PUBLICAS else RUTA_LOGIN


def armar_aviso_version(ruta_estado: Path) -> Callable[[ft.Page], None] | None:
    """
    Arma la busqueda de version nueva del arranque, o None si el usuario la desactivo.

    No va en `Dependencias`: no es de ninguna pantalla, corre una vez al abrir la ventana.

    Args:
        ruta_estado (Path): Archivo donde se recuerda el ultimo chequeo y la version omitida.

    Returns:
        Callable[[ft.Page], None] | None: Recibe la ventana y lanza la busqueda en segundo plano.
    """
    if os.environ.get(VAR_SIN_AVISO_VERSION) == "1":
        logger.info(f"Aviso de version nueva desactivado ({VAR_SIN_AVISO_VERSION}=1)")
        return None
    almacen = JsonEstadoAvisoAlmacen(ruta_estado)
    buscar_uc = BuscarActualizacionUseCase(GithubReleasesFuente(), almacen, VERSION)
    omitir_uc = OmitirVersionUseCase(almacen)
    return lambda page: buscar_version_en_segundo_plano(page, buscar_uc, omitir_uc)


def ruta_tras_cambiar_club(ruta: str) -> str:
    """
    A donde ir despues de cambiar de club desde la barra: la misma pantalla, salvo la de un partido.

    Args:
        ruta (str): La ruta en la que estaba el usuario.

    Returns:
        str: La misma ruta, o "/partidos" si era la de un partido (ese partido es del club anterior).
    """
    _, id_ruta = separar_ruta(ruta)
    return RUTA_PARTIDOS if id_ruta is not None else ruta


def crear_vista_error(ruta: str, mensaje: str, al_volver: Callable[[], None]) -> ft.View:
    """
    Pantalla que reemplaza a la que no se pudo armar: el mensaje y un boton para volver a Inicio.

    Args:
        ruta (str): Ruta que fallo; la vista la conserva para que la pantalla coincida con `page.route`.
        mensaje (str): Lo que ve el usuario (el de `registrar_error`).
        al_volver (Callable[[], None]): Lo que hace el boton "Volver a Inicio".

    Returns:
        ft.View: La vista de error.
    """
    return ft.View(
        route=ruta,
        padding=24,
        controls=[
            ft.Column(
                controls=[
                    ft.Text("No se pudo abrir esta pantalla", size=20, weight=ft.FontWeight.BOLD),
                    ft.Text(mensaje, selectable=True),
                    ft.FilledButton("Volver a Inicio", icon=ft.Icons.HOME, on_click=lambda: al_volver()),
                ],
                spacing=12,
            )
        ],
    )


def _main(page: ft.Page, deps: Dependencias, aviso_version: Callable[[ft.Page], None] | None = None) -> None:
    """
    Arma la ventana. No se llama a mano: la llama Flet una vez, cuando la ventana está lista.

    Args:
        page (ft.Page): La ventana que entrega Flet.
        deps (Dependencias): Casos de uso y sesion armados por `ejecutar()`.
        aviso_version (Callable[[ft.Page], None] | None): Busqueda de version nueva; None si esta desactivada.
    """
    aplicar_tema(page)  # tema, letra y tamaño de la ventana (US-111)
    aviso_club_pendiente: list[str | None] = [None]

    def _construir_clubes() -> ft.View:
        aviso = aviso_club_pendiente[0]
        aviso_club_pendiente[0] = None
        return crear_clubes_view(
            page,
            deps.crear_club_uc,
            deps.listar_clubes_uc,
            deps.cambiar_club_uc,
            deps.listar_clubes_rivales_uc,
            deps.renombrar_club_uc,
            deps.eliminar_club_uc,
            deps.listar_inscripciones_uc,
            deps.listar_jugadores_club_uc,
            deps.sesion,
            aviso=aviso,
        )

    def _construir_carga_partido(id_partido: int | None) -> ft.View:
        return crear_carga_partido_view(
            page,
            deps.cargar_partido_uc,
            deps.listar_competencias_uc,
            deps.listar_categorias_uc,
            deps.listar_clubes_todos_uc,
            deps.listar_inscripciones_uc,
            deps.listar_lista_uc,
            deps.listar_partidos_uc,
            deps.obtener_partido_uc,
            deps.obtener_boxscore_uc,
            deps.obtener_totales_uc,
            deps.sesion,
            id_partido,
        )

    # Tabla de rutas: cada lambda construye su pantalla recien al navegar (asi vuelve con los campos vacios).
    # Cada pantalla recibe solo lo que usa, nunca `deps` entero.
    rutas: dict[str, Callable[[], ft.View]] = {
        RUTA_LOGIN: lambda: crear_login_view(page, deps.login_uc, deps.sesion),
        RUTA_REGISTRO: lambda: crear_registro_view(page, deps.registrar_uc, deps.sesion),
        RUTA_INICIO: lambda: crear_inicio_view(page, deps.sesion, deps.listar_partidos_uc, deps.listar_lideres_uc),
        RUTA_CLUBES: _construir_clubes,
        RUTA_COMPETENCIAS: lambda: crear_competencias_view(
            page,
            deps.crear_competencia_uc,
            deps.listar_competencias_uc,
            deps.listar_categorias_uc,
            deps.habilitar_categoria_uc,
            deps.listar_categorias_comp_uc,
            deps.quitar_categoria_uc,
            deps.eliminar_competencia_uc,
            deps.sesion,
        ),
        RUTA_CATEGORIAS: lambda: crear_categorias_view(
            page,
            deps.crear_categoria_uc,
            deps.listar_categorias_uc,
            deps.eliminar_categoria_uc,
            deps.sesion,
        ),
        RUTA_INSCRIPCIONES: lambda: crear_inscripciones_view(
            page,
            deps.inscribir_club_uc,
            deps.listar_inscripciones_uc,
            deps.listar_competencias_uc,
            deps.listar_categorias_uc,
            deps.listar_categorias_comp_uc,
            deps.eliminar_inscripcion_uc,
            deps.listar_jugadores_club_uc,
            deps.agregar_jugadores_lista_uc,
            deps.listar_lista_uc,
            deps.sesion,
        ),
        RUTA_LISTAS: lambda: crear_lista_buena_fe_view(
            page,
            deps.listar_inscripciones_uc,
            deps.listar_competencias_uc,
            deps.listar_categorias_uc,
            deps.listar_lista_uc,
            deps.listar_jugadores_club_uc,
            deps.agregar_jugadores_lista_uc,
            deps.quitar_jugador_lista_uc,
            deps.vaciar_lista_uc,
            deps.eliminar_inscripcion_uc,
            deps.importar_lista_uc,
            deps.sesion,
        ),
        RUTA_JUGADORES: lambda: crear_jugadores_view(
            page,
            deps.listar_jugadores_club_uc,
            deps.registrar_jugador_uc,
            deps.vincular_jugador_uc,
            deps.desvincular_jugador_uc,
            deps.buscar_jugadores_uc,
            deps.editar_jugador_uc,
            deps.eliminar_jugador_uc,
            deps.listar_jugadores_todos_uc,
            deps.sesion,
        ),
        RUTA_PARTIDOS: lambda: crear_partidos_view(
            page,
            deps.listar_partidos_uc,
            deps.listar_clubes_todos_uc,
            deps.listar_inscripciones_uc,
            deps.listar_competencias_uc,
            deps.listar_categorias_uc,
            deps.sesion,
        ),
        RUTA_CARGAR_PARTIDO: lambda: _construir_carga_partido(None),
        RUTA_IMPORTAR_PLANILLA: lambda: crear_import_view(
            page, deps.importar_planilla_uc, deps.listar_competencias_uc, deps.listar_categorias_uc, deps.sesion
        ),
        RUTA_GUIA: lambda: crear_guia_view(page, deps.sesion),
    }
    # Rutas con un id al final: reciben el id ya separado ("/partidos/editar/5" -> 5)
    rutas_con_id: dict[str, Callable[[int], ft.View]] = {
        RUTA_EDITAR_PARTIDO: _construir_carga_partido,
        RUTA_DETALLE_PARTIDO: lambda id_partido: crear_detalle_partido_view(
            page,
            deps.listar_partidos_uc,
            deps.obtener_partido_uc,
            deps.obtener_boxscore_uc,
            deps.obtener_totales_uc,
            deps.eliminar_partido_uc,
            deps.sesion,
            id_partido,
        ),
    }

    def al_cambiar_ruta() -> None:
        """Handler de `on_route_change`: cada cambio de pantalla es una accion propia en el log (US-110)."""
        with nueva_accion("navegar"):
            logger.info("Navegar a %s", page.route, extra={"evento": "navegar", "ruta": page.route})
            _dibujar_ruta()

    def _dibujar_ruta() -> None:
        """Decide que pantalla corresponde a `page.route` y la dibuja."""
        autenticado = deps.sesion.is_authenticated()
        tiene_club = deps.sesion.club_activo() is not None
        destino_sin_club_guard = resolver_ruta(page.route, autenticado, tiene_club=True)
        destino = resolver_ruta(page.route, autenticado, tiene_club=tiene_club)
        if destino != destino_sin_club_guard:
            aviso_club_pendiente[0] = AVISO_REQUIERE_CLUB
        if destino != page.route:
            # La pantalla siempre coincide con page.route: se cambia la ruta y Flet vuelve a llamar a este handler.
            page.navigate(destino)
            return
        base, id_ruta = separar_ruta(destino)
        try:
            nueva_vista = rutas_con_id[base](id_ruta) if id_ruta is not None else rutas[destino]()
            if nueva_vista.appbar is not None:
                # La barra se rearma aca y no en cada pantalla: asi los clubes llegan una vez, desde `deps` (F17)
                clubes = deps.listar_clubes_uc.ejecutar(deps.sesion.usuario_actual().idUsuario)
                nueva_vista.appbar = crear_barra_superior(page, deps.sesion, clubes, _elegir_club)
        except Exception as e:
            # Frontera de errores de la navegacion: las pantallas llaman a casos de uso mientras se arman,
            # fuera de `ejecutar_mostrando_errores`. Sin esto Flet muestra el traceback y cierra la sesion.
            nueva_vista = crear_vista_error(destino, registrar_error(e), _volver_a_inicio)
        page.views.clear()
        page.views.append(nueva_vista)
        page.update()

    def _elegir_club(id_club: int) -> None:
        """Handler del menu de clubes de la barra: cambia el club activo y redibuja (F17)."""
        with nueva_accion("cambiar_club"):
            try:
                elegido = deps.cambiar_club_uc.ejecutar(deps.sesion.usuario_actual().idUsuario, id_club)
            except Exception as e:
                page.views.clear()
                page.views.append(crear_vista_error(page.route, registrar_error(e), _volver_a_inicio))
                page.update()
                return
            deps.sesion.set_active_club(elegido)
            destino = ruta_tras_cambiar_club(page.route)
            # Navegar a la misma ruta puede no disparar on_route_change: se redibuja a mano
            if destino == page.route:
                _dibujar_ruta()
            else:
                page.navigate(destino)

    def _volver_a_inicio() -> None:
        # Si fallo el propio Inicio, navegar a la misma ruta puede no disparar on_route_change: se redibuja a mano
        if page.route == RUTA_INICIO:
            al_cambiar_ruta()
        else:
            page.navigate(RUTA_INICIO)

    page.on_route_change = al_cambiar_ruta
    al_cambiar_ruta()  # dibuja la primera pantalla (al arrancar, page.route es "/")
    if aviso_version is not None:
        aviso_version(page)  # despues de dibujar: la consulta a GitHub nunca demora la primera pantalla


def texto_error_migracion(err: MigracionError) -> str:
    """El texto que ve el usuario cuando falla la migracion (F11).

    No promete que los datos quedaron intactos: si ya se habia copiado la base, una migracion pudo haberse
    aplicado antes de la que fallo. En ese caso dice donde esta la copia.
    """
    partes = [f"No se pudo iniciar StatsPro porque falló la actualización de la base de datos.\n\nDetalle: {err}"]
    if err.copia is not None:
        partes.append(
            f"Antes de actualizar se guardó una copia de tus datos en:\n{err.copia}\n"
            "Si la base quedó a medias, se puede volver a esa copia."
        )
    partes.append(f"Revisá el log en:\n{r.APP_LOG_FILE}")
    return "\n\n".join(partes)


def _mostrar_error_arranque(titulo: str, detalle: str) -> None:
    """Muestra por que no arranco la app (por ej., una migracion) en una ventana chica, sin abrir la app."""
    print(detalle, file=sys.stderr)

    def _pantalla_error(page: ft.Page) -> None:
        page.title = "StatsPro — Error al iniciar"
        page.window.width = 560
        page.window.height = 320
        page.padding = 24
        page.add(
            ft.Column(
                controls=[
                    ft.Text(titulo, size=20, weight=ft.FontWeight.BOLD),
                    ft.Text(detalle, selectable=True),
                ],
                spacing=12,
            )
        )

    ft.run(_pantalla_error, assets_dir=r.ASSETS_DIR)


def ejecutar() -> None:
    """
    Abre la base, arma las dependencias y la ventana; bloquea hasta que se cierra la ventana.

    Si algo falla antes de abrir la ventana, el motivo queda en el log y se muestra una ventana de error.
    """
    logger.info("Iniciando la interfaz grafica")
    db: SQLiteManager | None = None
    try:
        # El esquema y la sesion recordada son la accion "arranque" (US-110). ft.run queda afuera: si no,
        # las tareas de Flet heredarian este contexto y todos los clics saldrian con el mismo correlation_id.
        with nueva_accion("arranque"):
            try:
                # SQLite crea el archivo de la base, pero no su carpeta (la primera vez, ~/.statspro/ puede no existir)
                os.makedirs(r.DATOS_DIR, exist_ok=True)
                db = SQLiteManager(r.DB_FILE, r.MIGRATIONS_DIR, r.VISTA_SQL)
                conexion = db.connect()
                db.inicializar_schema()
                deps = construir_dependencias(conexion, Pbkdf2PasswordHasher(), JsonSesionAlmacen(Path(r.SESSION_FILE)))
            except MigracionError as err:
                logger.error("Arranque abortado por fallo de migracion", extra={"error": str(err)})
                _mostrar_error_arranque("Error al actualizar la base de datos", texto_error_migracion(err))
                return
            except Exception:
                # Red de seguridad: en el .exe no hay consola, lo que no quede en el log no se ve en ningun lado
                logger.exception("Arranque abortado por un error inesperado", extra={"evento": "error_arranque"})
                _mostrar_error_arranque(
                    "No se pudo iniciar StatsPro",
                    f"Ocurrió un error inesperado al iniciar. El detalle quedó en el log:\n{r.APP_LOG_FILE}",
                )
                return
        # assets_dir absoluta: relativa, Flet la buscaria desde donde se lanzo la app y no encontraria el logo
        aviso_version = armar_aviso_version(Path(r.AVISO_VERSION_FILE))
        ft.run(lambda page: _main(page, deps, aviso_version), assets_dir=r.ASSETS_DIR)
    finally:
        if db is not None:
            db.close_connection()
        logger.info("Interfaz grafica cerrada")


if __name__ == "__main__":
    ejecutar()
