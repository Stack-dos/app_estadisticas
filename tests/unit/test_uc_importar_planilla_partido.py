"""Tests unitarios de ImportarPlanillaPartidoUseCase (US-216).

Los dos casos de uso que compone (importar lista y cargar partido) son `MagicMock`: aca se prueba solo lo propio de
la planilla (TOTALES, inversion, duplicados, armado del boxscore y del reporte). Lo que hacen esos casos de uso con
la base lo prueba la integracion (`tests/integration/test_importar_planilla_partido.py`).
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from dobles_prueba import UnidadDeTrabajoFalsa

from aplicacion.casos_uso.importar_planilla_partido import ImportarPlanillaPartidoUseCase
from aplicacion.dtos.ingest_dto import (
    JugadorRepetidoImportacionDTO,
    PlanillaPartidoDTO,
    PreviewImportacionListaDTO,
    ResultadoImportacionListaDTO,
)
from aplicacion.dtos.partido_dto import BoxscoreDTO, CuartoDTO, PartidoDTO
from dominio.entidades.partido import Partido
from dominio.exceptions import DatoInvalidoError, PartidoYaCargadoError
from infraestructura.ingest.lectores import leer_planilla

FIXTURE = Path(__file__).parents[1] / "integration" / "fixtures" / "planilla_partido_anonima.xlsx"
LOCAL, VISITANTE = "CLUB LOS AROMOS", "DEPORTIVO LA RIBERA"
ID_CLUB = {LOCAL: 10, VISITANTE: 20}
COMP, CAT, FECHA = 1, 2, "2026-05-10"


@pytest.fixture
def planilla() -> PlanillaPartidoDTO:
    return leer_planilla(FIXTURE)


def _vista(club: str, id_club: int | None, repetidos: tuple[int, ...] = ()) -> PreviewImportacionListaDTO:
    return PreviewImportacionListaDTO(
        nombre_club=club,
        id_club=id_club,
        id_competencia=COMP,
        id_categoria=CAT,
        creara_club=id_club is None,
        habilitara_categoria=False,
        creara_inscripcion=False,
        nuevos=(),
        existentes=(),
        ambiguos=(),
        ausentes_en_archivo=(),
        repetidos=tuple(JugadorRepetidoImportacionDTO(i, 0, "X", "Y") for i in repetidos),
    )


def _resultado(club: str, cantidad: int, creados: int = 0) -> ResultadoImportacionListaDTO:
    """Lo que devolveria la importacion de la lista: ids 1000+, 1001+... para el local y 2000+ para el visitante."""
    base = ID_CLUB[club] * 100
    return ResultadoImportacionListaDTO(
        id_club=ID_CLUB[club],
        nombre_club=club,
        id_inscripcion=1,
        id_lista_buena_fe=1,
        club_creado=False,
        categoria_habilitada=False,
        inscripcion_creada=False,
        jugadores_creados=tuple(MagicMock() for _ in range(creados)),
        jugadores_revinculados=(),
        jugadores_agregados_a_lista=(),
        jugadores_ya_en_lista=(),
        ausentes_en_archivo=(),
        ids_por_indice=tuple(base + i for i in range(cantidad)),
    )


@pytest.fixture
def env(planilla: PlanillaPartidoDTO):
    """El caso de uso con sus dependencias falsas: los dos clubes existen y el partido no esta cargado."""
    importar_lista = MagicMock()
    importar_lista.preview.side_effect = lambda listado, *_: _vista(listado.club, ID_CLUB[listado.club])
    cantidades = {LOCAL: len(planilla.local.jugadores), VISITANTE: len(planilla.visitante.jugadores)}
    importar_lista.confirmar.side_effect = lambda listado, *_, **__: _resultado(listado.club, cantidades[listado.club])
    cargar_partido = MagicMock()
    cargar_partido.ejecutar.return_value = PartidoDTO(
        fecha=FECHA, idCompetencia=COMP, idCategoria=CAT, idClubLocal=10, idClubVisitante=20, idPartido=99
    )
    repo_partido = MagicMock()
    repo_partido.buscar_por_club.return_value = []
    uow = _UnidadQueMira()
    uc = ImportarPlanillaPartidoUseCase(importar_lista, cargar_partido, repo_partido, uow)
    return MagicMock(uc=uc, importar=importar_lista, cargar=cargar_partido, repo_partido=repo_partido, uow=uow)


class _UnidadQueMira(UnidadDeTrabajoFalsa):
    """Ademas de contar, dice si hay una transaccion abierta."""

    abierta = False

    @contextmanager
    def transaccion(self) -> Iterator[None]:
        self.abierta = True
        try:
            with super().transaccion():
                yield
        finally:
            self.abierta = False


def _partido_cargado(id_local: int, id_visitante: int, fecha: str = FECHA) -> Partido:
    return Partido(
        fecha=fecha,
        estadio=None,
        idCompetencia=COMP,
        idCategoria=CAT,
        idClubLocal=id_local,
        idClubVisitante=id_visitante,
        idPartido=5,
    )


def _totales(planilla: PlanillaPartidoDTO) -> list[MagicMock]:
    """Los puntos de cada club en el partido ya cargado: los mismos que trae la planilla."""
    return [
        MagicMock(idClub=10, puntos=planilla.local.totales.puntos),
        MagicMock(idClub=20, puntos=planilla.visitante.totales.puntos),
    ]


def _boxscores(env) -> tuple[PartidoDTO, BoxscoreDTO, BoxscoreDTO]:
    partido, local, visitante = env.cargar.ejecutar.call_args.args
    return partido, local, visitante


# --- preview -------------------------------------------------------------------------------------------------


def test_preview_no_guarda_nada(env, planilla):
    """AC1: solo lee; ni confirma listas ni carga el partido."""
    vista = env.uc.preview(planilla, COMP, CAT, fecha=FECHA)

    assert (vista.local.nombre_club, vista.visitante.nombre_club) == (LOCAL, VISITANTE)
    assert vista.diferencias == ()
    assert vista.ya_cargado is False
    env.importar.confirmar.assert_not_called()
    env.cargar.ejecutar.assert_not_called()
    assert env.uow.confirmadas == 0


def test_preview_arma_el_listado_de_cada_equipo_desde_la_planilla(env, planilla):
    env.uc.preview(planilla, COMP, CAT)

    listado_local = env.importar.preview.call_args_list[0].args[0]
    assert listado_local.club == LOCAL
    assert listado_local.nombres == tuple(f.nombre for f in planilla.local.jugadores)
    assert listado_local.categoria == planilla.categoria


def test_preview_avisa_las_diferencias_contra_totales(env, planilla):
    planilla = replace(planilla, local=replace(planilla.local, totales=replace(planilla.local.totales, puntos=99)))

    vista = env.uc.preview(planilla, COMP, CAT)

    assert [(d.equipo, d.columna) for d in vista.diferencias] == [(LOCAL, "puntos")]


def test_preview_avisa_el_partido_ya_cargado_aunque_este_invertido(env, planilla):
    """AC4 en la vista previa: el mismo partido cargado con local y visitante al reves tambien cuenta."""
    env.repo_partido.buscar_por_club.return_value = [_partido_cargado(id_local=20, id_visitante=10)]
    env.repo_partido.totales_por_partido.return_value = _totales(planilla)

    assert env.uc.preview(planilla, COMP, CAT, fecha=FECHA).ya_cargado is True


def test_preview_con_los_puntos_cruzados_no_es_el_mismo_partido(env, planilla):
    """Se comparan los puntos de cada club, no el par: 58-35 no es 35-58."""
    env.repo_partido.buscar_por_club.return_value = [_partido_cargado(10, 20)]
    local, visitante = _totales(planilla)
    env.repo_partido.totales_por_partido.return_value = [
        MagicMock(idClub=local.idClub, puntos=visitante.puntos),
        MagicMock(idClub=visitante.idClub, puntos=local.puntos),
    ]

    assert env.uc.preview(planilla, COMP, CAT, fecha=FECHA).ya_cargado is False


def test_preview_otro_dia_no_es_el_mismo_partido(env, planilla):
    env.repo_partido.buscar_por_club.return_value = [_partido_cargado(10, 20, fecha="2026-05-11")]

    assert env.uc.preview(planilla, COMP, CAT, fecha=FECHA).ya_cargado is False


def test_preview_sin_fecha_o_con_un_club_nuevo_no_busca_el_partido(env, planilla):
    env.uc.preview(planilla, COMP, CAT)
    env.importar.preview.side_effect = lambda listado, *_: _vista(listado.club, None)
    env.uc.preview(planilla, COMP, CAT, fecha=FECHA)

    env.repo_partido.buscar_por_club.assert_not_called()


def test_preview_con_fecha_invalida_se_rechaza(env, planilla):
    with pytest.raises(DatoInvalidoError, match="AAAA-MM-DD"):
        env.uc.preview(planilla, COMP, CAT, fecha="10/05/2026")


def test_preview_invertido_toma_al_segundo_club_como_local(env, planilla):
    vista = env.uc.preview(planilla, COMP, CAT, invertir=True)

    assert (vista.local.nombre_club, vista.visitante.nombre_club) == (VISITANTE, LOCAL)


# --- confirmar -----------------------------------------------------------------------------------------------


def test_confirmar_rechaza_la_planilla_que_no_coincide_con_totales_sin_escribir(env, planilla, registros_log):
    """AC2: el error dice equipo y columna, y no se llega a tocar ningun club."""
    planilla = replace(
        planilla, visitante=replace(planilla.visitante, totales=replace(planilla.visitante.totales, t3c=0))
    )

    with pytest.raises(DatoInvalidoError, match=f"{VISITANTE}, columna t3c"):
        env.uc.confirmar(planilla, COMP, CAT, FECHA)

    env.importar.confirmar.assert_not_called()
    env.cargar.ejecutar.assert_not_called()
    assert any(getattr(r, "causa", None) == "totales" for r in registros_log)


def test_confirmar_con_fecha_invalida_se_rechaza(env, planilla):
    with pytest.raises(DatoInvalidoError, match="AAAA-MM-DD"):
        env.uc.confirmar(planilla, COMP, CAT, "2026-13-01")
    env.importar.confirmar.assert_not_called()


def test_confirmar_arma_el_boxscore_con_el_jugador_de_cada_fila(env, planilla):
    env.uc.confirmar(planilla, COMP, CAT, FECHA)

    partido, local, visitante = _boxscores(env)
    assert (partido.fecha, partido.idCompetencia, partido.idCategoria) == (FECHA, COMP, CAT)
    assert (partido.idClubLocal, partido.idClubVisitante) == (10, 20)
    assert local.idClub == 10 and visitante.idClub == 20
    assert [e.idJugador for e in local.estadisticas] == [1000 + i for i in range(len(planilla.local.jugadores))]
    primera, fila = local.estadisticas[0], planilla.local.jugadores[0]
    assert primera.minutosJugados == fila.minutos
    assert (primera.puntos, primera.t2c, primera.t3l, primera.rebotesDef, primera.faltasRecibidas) == (
        fila.puntos,
        fila.t2c,
        fila.t3l,
        fila.rebotesDef,
        fila.faltasRecibidas,
    )


def test_confirmar_todo_va_en_una_sola_transaccion(env, planilla):
    """AC3: las dos listas y el partido se escriben con la transaccion abierta, y se confirma una sola vez."""
    adentro = []
    env.importar.confirmar.side_effect = lambda listado, *_, **__: (
        adentro.append(env.uow.abierta) or _resultado(listado.club, len(planilla.local.jugadores))
    )
    retorno = env.cargar.ejecutar.return_value
    env.cargar.ejecutar.side_effect = lambda *_: adentro.append(env.uow.abierta) or retorno

    env.uc.confirmar(planilla, COMP, CAT, FECHA)

    assert adentro == [True, True, True]
    assert env.uow.confirmadas == 1


def test_confirmar_invertido_cambia_local_visitante_y_sus_resoluciones(env, planilla):
    env.uc.confirmar(
        planilla, COMP, CAT, FECHA, invertir=True, resoluciones_local={0: 7}, resoluciones_visitante={1: None}
    )

    partido, local, _ = _boxscores(env)
    assert (partido.idClubLocal, partido.idClubVisitante) == (20, 10)
    assert local.idClub == 20
    confirmaciones = {c.args[0].club: c.kwargs for c in env.importar.confirmar.call_args_list}
    assert confirmaciones[VISITANTE]["resoluciones_ambiguos"] == {0: 7}
    assert confirmaciones[LOCAL]["resoluciones_ambiguos"] == {1: None}


def test_confirmar_usa_la_fecha_del_partido_para_las_listas(env, planilla):
    env.uc.confirmar(planilla, COMP, CAT, " 2026-05-10 ")

    assert {c.kwargs["fecha_presentacion"] for c in env.importar.confirmar.call_args_list} == {FECHA}


def test_confirmar_da_de_alta_cada_nombre_repetido(env, planilla):
    """Dos filas de un boxscore son dos jugadores aunque se llamen igual."""
    env.importar.preview.side_effect = lambda listado, *_: _vista(
        listado.club, ID_CLUB[listado.club], repetidos=(3, 5) if listado.club == LOCAL else ()
    )

    env.uc.confirmar(planilla, COMP, CAT, FECHA)

    confirmaciones = {c.args[0].club: c.kwargs for c in env.importar.confirmar.call_args_list}
    assert confirmaciones[LOCAL]["repetidos_son_otros"] == [3, 5]
    assert confirmaciones[VISITANTE]["repetidos_son_otros"] == []


def test_confirmar_pasa_los_cuartos_con_el_id_de_cada_club(env, planilla):
    env.uc.confirmar(planilla, COMP, CAT, FECHA, cuartos=[(10, 8), (12, 15)])

    partido, _, _ = _boxscores(env)
    assert partido.cuartos == [CuartoDTO(10, 1, 10), CuartoDTO(20, 1, 8), CuartoDTO(10, 2, 12), CuartoDTO(20, 2, 15)]


def test_confirmar_rechaza_el_partido_ya_cargado_y_deshace_todo(env, planilla, registros_log):
    """AC4: el aviso llega antes de cargar el partido, y la transaccion deshace las listas."""
    env.repo_partido.buscar_por_club.return_value = [_partido_cargado(10, 20)]
    env.repo_partido.totales_por_partido.return_value = _totales(planilla)

    with pytest.raises(PartidoYaCargadoError, match="ya está cargado"):
        env.uc.confirmar(planilla, COMP, CAT, FECHA)

    env.cargar.ejecutar.assert_not_called()
    assert (env.uow.confirmadas, env.uow.deshechas) == (0, 1)
    assert any(getattr(r, "causa", None) == "ya_cargado" for r in registros_log)


def test_confirmar_si_falla_el_partido_no_queda_nada(env, planilla):
    """AC3: un error de `CargarPartidoUseCase` deshace tambien las listas importadas antes."""
    env.cargar.ejecutar.side_effect = DatoInvalidoError("empate")

    with pytest.raises(DatoInvalidoError, match="empate"):
        env.uc.confirmar(planilla, COMP, CAT, FECHA)

    assert (env.uow.confirmadas, env.uow.deshechas) == (0, 1)


def test_confirmar_devuelve_el_reporte_y_lo_deja_en_el_log(env, planilla, registros_log):
    """AC5: cantidades por tipo de jugador, sin nombres en el log (F02)."""
    total = len(planilla.local.jugadores) + len(planilla.visitante.jugadores)
    env.importar.confirmar.side_effect = lambda listado, *_, **__: _resultado(
        listado.club, len(planilla.local.jugadores if listado.club == LOCAL else planilla.visitante.jugadores), 2
    )

    reporte = env.uc.confirmar(planilla, COMP, CAT, FECHA, resoluciones_local={0: 7, 1: None})

    assert reporte.id_partido == 99
    assert (reporte.jugadores_procesados, reporte.jugadores_creados, reporte.jugadores_existentes) == (
        total,
        4,
        total - 4,
    )
    assert reporte.ambiguos_resueltos == 2
    (registro,) = [r for r in registros_log if getattr(r, "evento", None) == "planilla_partido_importada"]
    assert (registro.id_partido, registro.jugadores_creados) == (99, 4)
    assert LOCAL not in registro.getMessage()
