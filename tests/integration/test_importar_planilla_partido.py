"""Tests de integracion de ImportarPlanillaPartidoUseCase sobre SQLite en memoria (US-216).

Importan la planilla anonimizada (Excel y PDF del mismo partido) con repositorios reales:
- AC1: `preview()` no cambia ninguna tabla.
- AC3: todo va en una transaccion: si el partido falla, no queda ni el club ni sus jugadores.
- AC4: reimportar el mismo partido (tambien desde el PDF, o invertido) se rechaza.
- Casos de la US: club que ya existe sin inscripcion, jugador ambiguo.
"""

import sqlite3
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from aplicacion.casos_uso.cargar_partido import CargarPartidoUseCase
from aplicacion.casos_uso.crear_categoria import CrearCategoriaUseCase
from aplicacion.casos_uso.crear_club import CrearClubUseCase
from aplicacion.casos_uso.crear_competencia import CrearCompetenciaUseCase
from aplicacion.casos_uso.importar_lista_buena_fe import ImportarListaBuenaFeUseCase
from aplicacion.casos_uso.importar_planilla_partido import ImportarPlanillaPartidoUseCase
from aplicacion.casos_uso.registrar_jugador import RegistrarJugadorUseCase
from aplicacion.casos_uso.vincular_jugador_club import VincularJugadorAClubUseCase
from aplicacion.dtos.categoria_dto import CrearCategoriaDTO
from aplicacion.dtos.club_dto import CrearClubDTO, VincularJugadorClubDTO
from aplicacion.dtos.competencia_dto import CrearCompetenciaDTO
from aplicacion.dtos.ingest_dto import PlanillaPartidoDTO
from aplicacion.dtos.jugador_dto import CrearJugadorDTO
from aplicacion.servicios.identificador_jugadores import separar_nombre
from aplicacion.servicios.validar_totales import con_totales_recalculados
from dominio.exceptions import CuartosInconsistentesError, DatoInvalidoError, PartidoYaCargadoError
from infraestructura.ingest.lectores import leer_planilla
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.repositorios.sqlite_club_repositorio import SqliteClubRepositorio
from infraestructura.repositorios.sqlite_competencia_repositorio import SqliteCompetenciaRepositorio
from infraestructura.repositorios.sqlite_jugador_repositorio import SqliteJugadorRepositorio
from infraestructura.repositorios.sqlite_partido_repositorio import SqlitePartidoRepositorio

FIXTURES_DIR = Path(__file__).parent / "fixtures"
FIXTURE_EXCEL = FIXTURES_DIR / "planilla_partido_anonima.xlsx"
FIXTURE_PDF = FIXTURES_DIR / "planilla_partido_anonima.pdf"
FIXTURE_EXCEL_2024 = FIXTURES_DIR / "planilla_partido_cabb_2024_anonima.xlsx"
FECHA = "2026-05-10"
TABLAS = (
    "club",
    "usuarioClub",
    "competenciaCategoria",
    "inscripcion",
    "listaBuenaFe",
    "jugador",
    "jugadorClub",
    "jugadorListaBuenaFe",
    "partido",
    "jugadorPartido",
    "partidoCuarto",
)


def _con_otro_resultado(planilla: PlanillaPartidoDTO) -> PlanillaPartidoDTO:
    """La misma planilla con un libre convertido mas para el primer jugador del local."""
    primero, *resto = planilla.local.jugadores
    primero = replace(primero, puntos=primero.puntos + 1, t1c=primero.t1c + 1, t1l=primero.t1l + 1)
    return con_totales_recalculados(replace(planilla, local=replace(planilla.local, jugadores=(primero, *resto))))


def _conteos(conexion: sqlite3.Connection) -> dict[str, int]:
    """Filas de cada tabla que toca una importacion, para probar que no cambio nada."""
    return {t: int(conexion.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]) for t in TABLAS}  # noqa: S608


@pytest.fixture
def env(db_conexion_sin_seed: sqlite3.Connection) -> SimpleNamespace:
    """El caso de uso armado como en la app: repositorios reales y una sola unidad de trabajo compartida."""
    conn = db_conexion_sin_seed
    repo_club = SqliteClubRepositorio(conn)
    repo_comp = SqliteCompetenciaRepositorio(conn)
    repo_jug = SqliteJugadorRepositorio(conn)
    repo_partido = SqlitePartidoRepositorio(conn)
    uow = SqliteUnidadDeTrabajo(conn)

    categoria = CrearCategoriaUseCase(repo_comp, unidad_de_trabajo=uow).ejecutar(CrearCategoriaDTO(nombre="U13 Mixto"))
    competencia = CrearCompetenciaUseCase(repo_comp, unidad_de_trabajo=uow).ejecutar(
        CrearCompetenciaDTO(nombre="Asociación", anio=2026, idCategorias=[])
    )
    assert categoria is not None and competencia is not None

    uc = ImportarPlanillaPartidoUseCase(
        ImportarListaBuenaFeUseCase(repo_club, repo_comp, repo_jug, uow),
        CargarPartidoUseCase(repo_partido, repo_comp, repo_jug, repo_club, uow),
        repo_partido,
        uow,
    )
    return SimpleNamespace(
        conn=conn,
        uc=uc,
        repo_partido=repo_partido,
        repo_comp=repo_comp,
        repo_jug=repo_jug,
        crear_club=CrearClubUseCase(repo_club, unidad_de_trabajo=uow),
        registrar_jug=RegistrarJugadorUseCase(repo_jug, unidad_de_trabajo=uow),
        vincular=VincularJugadorAClubUseCase(repo_jug, repo_club, unidad_de_trabajo=uow),
        comp=competencia.idCompetencia,
        cat=categoria.idCategoria,
    )


def test_preview_no_cambia_nada_y_avisa_lo_que_se_crearia(env):
    planilla = leer_planilla(FIXTURE_EXCEL)
    antes = _conteos(env.conn)

    vista = env.uc.preview(planilla, env.comp, env.cat, fecha=FECHA)

    assert _conteos(env.conn) == antes
    assert vista.diferencias == ()
    assert vista.ya_cargado is False
    for lado, equipo in ((vista.local, planilla.local), (vista.visitante, planilla.visitante)):
        assert lado.creara_club and lado.habilitara_categoria and lado.creara_inscripcion
        assert len(lado.nuevos) == len(equipo.jugadores) == 12


def test_confirmar_guarda_los_dos_clubes_sus_listas_y_el_boxscore(env, registros_log):
    planilla = leer_planilla(FIXTURE_EXCEL)

    reporte = env.uc.confirmar(planilla, env.comp, env.cat, FECHA, cuartos=[(10, 15), (5, 12), (12, 16), (8, 15)])

    partido = env.repo_partido.buscar_por_id(reporte.id_partido)
    assert partido is not None
    assert (partido.fecha, partido.idClubLocal, partido.idClubVisitante) == (
        FECHA,
        reporte.local.id_club,
        reporte.visitante.id_club,
    )
    boxscore = env.repo_partido.boxscore_por_partido(reporte.id_partido)
    assert len(boxscore) == 24
    puntos = {
        id_club: sum(f.puntos for f in boxscore if f.idClub == id_club)
        for id_club in (reporte.local.id_club, reporte.visitante.id_club)
    }
    assert puntos == {reporte.local.id_club: 35, reporte.visitante.id_club: 58}
    assert len(env.repo_partido.cuartos_por_partido(reporte.id_partido)) == 8
    assert (reporte.jugadores_procesados, reporte.jugadores_creados, reporte.jugadores_existentes) == (24, 24, 0)
    # Los clubes de otros equipos se crean sin vinculo con el usuario
    assert _conteos(env.conn)["usuarioClub"] == 0
    assert any(getattr(r, "evento", None) == "planilla_partido_importada" for r in registros_log)


@pytest.mark.parametrize(
    ("segundo_archivo", "invertir"), [(FIXTURE_EXCEL, False), (FIXTURE_PDF, False), (FIXTURE_EXCEL, True)]
)
def test_reimportar_el_mismo_partido_se_rechaza_sin_cambiar_nada(env, segundo_archivo, invertir):
    """AC4: el Excel otra vez, el PDF del mismo partido o la planilla invertida son el mismo partido."""
    env.uc.confirmar(leer_planilla(FIXTURE_EXCEL), env.comp, env.cat, FECHA)
    segunda = leer_planilla(segundo_archivo)
    antes = _conteos(env.conn)

    assert env.uc.preview(segunda, env.comp, env.cat, fecha=FECHA, invertir=invertir).ya_cargado is True
    with pytest.raises(PartidoYaCargadoError):
        env.uc.confirmar(segunda, env.comp, env.cat, FECHA, invertir=invertir)

    assert _conteos(env.conn) == antes


@pytest.mark.parametrize("invertir", [False, True], ids=["mismo-local", "ida-y-vuelta"])
def test_el_mismo_cruce_el_mismo_dia_con_otro_resultado_es_otro_partido(env, invertir):
    """Sin la fecha real se pone la misma a todo un torneo: el resultado distingue un partido de otro."""
    primera = leer_planilla(FIXTURE_EXCEL)
    env.uc.confirmar(primera, env.comp, env.cat, FECHA)
    segunda = _con_otro_resultado(primera)

    assert env.uc.preview(segunda, env.comp, env.cat, fecha=FECHA, invertir=invertir).ya_cargado is False
    env.uc.confirmar(segunda, env.comp, env.cat, FECHA, invertir=invertir)

    assert _conteos(env.conn)["partido"] == 2
    with pytest.raises(PartidoYaCargadoError):
        env.uc.confirmar(segunda, env.comp, env.cat, FECHA)


def test_el_mismo_cruce_otro_dia_si_se_importa_y_reconoce_a_los_jugadores(env):
    env.uc.confirmar(leer_planilla(FIXTURE_EXCEL), env.comp, env.cat, FECHA)

    reporte = env.uc.confirmar(leer_planilla(FIXTURE_PDF), env.comp, env.cat, "2026-08-02", invertir=True)

    assert (reporte.jugadores_creados, reporte.jugadores_existentes) == (0, 24)
    assert _conteos(env.conn)["partido"] == 2


def test_si_el_partido_falla_no_queda_nada_y_se_puede_reimportar(env):
    """AC3: con cuartos que no suman, se deshacen tambien los clubes, las listas y los jugadores."""
    planilla = leer_planilla(FIXTURE_EXCEL)
    antes = _conteos(env.conn)

    with pytest.raises(CuartosInconsistentesError):
        env.uc.confirmar(planilla, env.comp, env.cat, FECHA, cuartos=[(1, 1)])

    assert _conteos(env.conn) == antes
    reporte = env.uc.confirmar(planilla, env.comp, env.cat, FECHA)
    assert reporte.jugadores_creados == 24


def test_planilla_que_no_coincide_con_totales_se_rechaza(env):
    """AC2."""
    planilla = leer_planilla(FIXTURE_EXCEL)
    planilla = replace(planilla, local=replace(planilla.local, jugadores=planilla.local.jugadores[1:]))
    antes = _conteos(env.conn)

    assert {d.columna for d in env.uc.preview(planilla, env.comp, env.cat).diferencias} >= {"puntos", "minutos"}
    with pytest.raises(DatoInvalidoError, match="TOTALES"):
        env.uc.confirmar(planilla, env.comp, env.cat, FECHA)

    assert _conteos(env.conn) == antes


def test_club_existente_sin_inscripcion_y_jugador_ambiguo(env):
    """El local ya existe con dos chicos que se llaman como la primera fila: el usuario elige uno."""
    planilla = leer_planilla(FIXTURE_EXCEL)
    club = env.crear_club.ejecutar(CrearClubDTO(nombre=planilla.local.club), idUsuario=None)
    assert club is not None
    nombre, apellido = separar_nombre(planilla.local.jugadores[0].nombre)
    homonimos = []
    for anio in (2012, 2013):
        jugador = env.registrar_jug.ejecutar(CrearJugadorDTO(nombre=nombre, apellido=apellido, anioNacimiento=anio))
        assert jugador is not None
        env.vincular.ejecutar(VincularJugadorClubDTO(idJugador=jugador.id, idClub=club.idClub, fechaDesde="2025-01-01"))
        homonimos.append(jugador.id)

    vista = env.uc.preview(planilla, env.comp, env.cat, fecha=FECHA)
    assert vista.local.id_club == club.idClub
    assert vista.local.creara_inscripcion is True
    assert [a.indice for a in vista.local.ambiguos] == [0]

    with pytest.raises(DatoInvalidoError):
        env.uc.confirmar(planilla, env.comp, env.cat, FECHA)

    reporte = env.uc.confirmar(planilla, env.comp, env.cat, FECHA, resoluciones_local={0: homonimos[1]})

    assert reporte.local.id_club == club.idClub
    assert reporte.local.ids_por_indice[0] == homonimos[1]
    assert reporte.ambiguos_resueltos == 1
    fila = next(f for f in env.repo_partido.boxscore_por_partido(reporte.id_partido) if f.idJugador == homonimos[1])
    assert fila.puntos == planilla.local.jugadores[0].puntos


@pytest.mark.parametrize("archivo", [FIXTURE_EXCEL, FIXTURE_PDF, FIXTURE_EXCEL_2024], ids=["excel", "pdf", "cabb-2024"])
def test_guarda_dorsal_titular_val_y_mas_menos_de_cada_jugador(env, archivo):
    """US-233: lo que lee el lector es lo que queda en la base, y lo que el archivo no trae queda en None."""
    planilla = leer_planilla(archivo)

    reporte = env.uc.confirmar(planilla, env.comp, env.cat, FECHA)

    guardado = {
        f.idJugador: (f.dorsal, f.titular, f.valoracion, f.masMenos)
        for f in env.repo_partido.boxscore_por_partido(reporte.id_partido)
    }
    leido = {
        id_jugador: (j.dorsal, j.titular, j.valoracion, j.masMenos)
        for equipo, res in ((planilla.local, reporte.local), (planilla.visitante, reporte.visitante))
        for j, id_jugador in zip(equipo.jugadores, res.ids_por_indice, strict=True)
    }
    assert guardado == leido
    assert all(val is not None for _, _, val, _ in guardado.values())
    assert all((titular is not None) == (archivo is FIXTURE_PDF) for _, titular, _, _ in guardado.values())
    assert all((mas_menos is None) == (archivo is FIXTURE_EXCEL_2024) for *_, mas_menos in guardado.values())
