"""Armado de los casos de uso sobre SQLite: el centro del composition root (US-236).

No conoce a la API: ella abre la conexion, crea la sesion y llama a `armar_dependencias`.
"""

import sqlite3
from dataclasses import dataclass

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
from aplicacion.casos_uso.obtener_boxscore_jugador import ObtenerBoxscoreJugadorUseCase
from aplicacion.casos_uso.obtener_boxscore_partido import ObtenerBoxscorePartidoUseCase
from aplicacion.casos_uso.obtener_partido import ObtenerPartidoUseCase
from aplicacion.casos_uso.obtener_totales_partido import ObtenerTotalesPartidoUseCase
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
from dominio.servicios.password_hasher import PasswordHasher
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.repositorios.sqlite_club_repositorio import SqliteClubRepositorio
from infraestructura.repositorios.sqlite_competencia_repositorio import SqliteCompetenciaRepositorio
from infraestructura.repositorios.sqlite_jugador_repositorio import SqliteJugadorRepositorio
from infraestructura.repositorios.sqlite_partido_repositorio import SqlitePartidoRepositorio
from infraestructura.repositorios.sqlite_usuario_repositorio import SqliteUsuarioRepositorio

# Con STATSPRO_SIN_AVISO_VERSION=1 la app no consulta GitHub al arrancar (privacidad; RUNBOOK)
VAR_SIN_AVISO_VERSION = "STATSPRO_SIN_AVISO_VERSION"


@dataclass
class Dependencias:
    """Lo que usa una interfaz: la sesion y los casos de uso (nunca repositorios ni la conexion)."""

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
    cambiar_categorias_comp_uc: CambiarCategoriasDeCompetenciaUseCase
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
    crear_jugador_en_club_uc: CrearJugadorEnClubUseCase
    desvincular_jugador_uc: DesvincularJugadorDeClubUseCase
    buscar_jugadores_uc: BuscarJugadoresPorNombreUseCase
    listar_jugadores_todos_uc: ListarJugadoresTodosUseCase
    editar_jugador_uc: EditarJugadorUseCase
    eliminar_jugador_uc: EliminarJugadorUseCase
    listar_jugadores_duplicados_uc: ListarJugadoresDuplicadosUseCase
    fusionar_jugadores_uc: FusionarJugadoresUseCase
    listar_partidos_uc: ListarPartidosPorClubUseCase
    obtener_boxscore_uc: ObtenerBoxscorePartidoUseCase
    obtener_boxscore_jugador_uc: ObtenerBoxscoreJugadorUseCase
    obtener_totales_uc: ObtenerTotalesPartidoUseCase
    listar_lideres_uc: ListarLideresClubUseCase
    cargar_partido_uc: CargarPartidoUseCase
    importar_planilla_uc: ImportarPlanillaPartidoUseCase
    obtener_partido_uc: ObtenerPartidoUseCase
    eliminar_partido_uc: EliminarPartidoUseCase
    listar_clubes_rivales_uc: ListarClubesRivalesUseCase
    renombrar_club_uc: RenombrarClubUseCase
    eliminar_club_uc: EliminarClubUseCase


def armar_dependencias(conexion: sqlite3.Connection, hasher: PasswordHasher, sesion: SessionManager) -> Dependencias:
    """
    Arma repositorios y casos de uso sobre una conexion ya abierta.

    Todos comparten la conexion: por eso la unidad de trabajo confirma o deshace lo que escribieron juntos (F08).

    Args:
        conexion (sqlite3.Connection): Conexion abierta y con el esquema inicializado.
        hasher (PasswordHasher): Hasher de contraseñas (en los tests, uno con pocas iteraciones).
        sesion (SessionManager): La sesion de la app; vive mas que la conexion.

    Returns:
        Dependencias: La sesion y los casos de uso listos para usar.
    """
    repo_usuario = SqliteUsuarioRepositorio(conexion)
    repo_club = SqliteClubRepositorio(conexion)
    repo_competencia = SqliteCompetenciaRepositorio(conexion)
    repo_jugador = SqliteJugadorRepositorio(conexion)
    repo_partido = SqlitePartidoRepositorio(conexion)
    unidad_de_trabajo = SqliteUnidadDeTrabajo(conexion)
    cambiar_club_uc = CambiarClubActivoUseCase(repo_club)
    agregar_jugador_lista_uc = AgregarJugadorAListaBuenaFeUseCase(
        repo_competencia, repo_jugador, unidad_de_trabajo=unidad_de_trabajo
    )
    importar_lista_uc = ImportarListaBuenaFeUseCase(repo_club, repo_competencia, repo_jugador, unidad_de_trabajo)
    cargar_partido_uc = CargarPartidoUseCase(repo_partido, repo_competencia, repo_jugador, repo_club, unidad_de_trabajo)
    habilitar_categoria_uc = HabilitarCategoriaEnCompetenciaUseCase(
        repo_competencia, unidad_de_trabajo=unidad_de_trabajo
    )
    quitar_categoria_uc = QuitarCategoriaDeCompetenciaUseCase(repo_competencia, unidad_de_trabajo=unidad_de_trabajo)
    listar_categorias_comp_uc = ListarCategoriasDeCompetenciaUseCase(repo_competencia)
    registrar_jugador_uc = RegistrarJugadorUseCase(repo_jugador, unidad_de_trabajo=unidad_de_trabajo)
    vincular_jugador_uc = VincularJugadorAClubUseCase(repo_jugador, repo_club, unidad_de_trabajo=unidad_de_trabajo)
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
        habilitar_categoria_uc=habilitar_categoria_uc,
        listar_categorias_comp_uc=listar_categorias_comp_uc,
        quitar_categoria_uc=quitar_categoria_uc,
        cambiar_categorias_comp_uc=CambiarCategoriasDeCompetenciaUseCase(
            habilitar_categoria_uc, quitar_categoria_uc, listar_categorias_comp_uc, unidad_de_trabajo
        ),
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
        registrar_jugador_uc=registrar_jugador_uc,
        vincular_jugador_uc=vincular_jugador_uc,
        crear_jugador_en_club_uc=CrearJugadorEnClubUseCase(
            registrar_jugador_uc, vincular_jugador_uc, unidad_de_trabajo
        ),
        desvincular_jugador_uc=DesvincularJugadorDeClubUseCase(repo_jugador, unidad_de_trabajo=unidad_de_trabajo),
        buscar_jugadores_uc=BuscarJugadoresPorNombreUseCase(repo_jugador),
        listar_jugadores_todos_uc=ListarJugadoresTodosUseCase(repo_jugador),
        editar_jugador_uc=EditarJugadorUseCase(repo_jugador, unidad_de_trabajo=unidad_de_trabajo),
        eliminar_jugador_uc=EliminarJugadorUseCase(repo_jugador, unidad_de_trabajo=unidad_de_trabajo),
        listar_jugadores_duplicados_uc=ListarJugadoresDuplicadosUseCase(repo_jugador),
        fusionar_jugadores_uc=FusionarJugadoresUseCase(repo_jugador, unidad_de_trabajo),
        listar_partidos_uc=ListarPartidosPorClubUseCase(repo_partido),
        obtener_boxscore_uc=ObtenerBoxscorePartidoUseCase(repo_partido),
        obtener_boxscore_jugador_uc=ObtenerBoxscoreJugadorUseCase(repo_partido),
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


def restaurar_sesion(conexion: sqlite3.Connection, almacen: SesionAlmacen, sesion: SessionManager) -> None:
    """Abre en `sesion` la sesion recordada, si hay una y sigue siendo valida (US-106)."""
    cambiar_club_uc = CambiarClubActivoUseCase(SqliteClubRepositorio(conexion))
    RestaurarSesionUseCase(almacen, SqliteUsuarioRepositorio(conexion), cambiar_club_uc, sesion).ejecutar()
