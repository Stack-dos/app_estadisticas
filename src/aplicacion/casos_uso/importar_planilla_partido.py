"""Caso de uso para importar una planilla de partido de Gesdeportiva (US-216).

No tiene reglas propias sobre clubes, jugadores ni boxscore: las toma de los casos de uso que ya las tienen.
- `ImportarListaBuenaFeUseCase` (US-212) resuelve cada equipo como si fuera un listado: crea el club sin vinculo
  con el usuario, habilita la categoria, inscribe con lista y da de alta o reconoce a cada jugador.
- `CargarPartidoUseCase` (US-108) valida el boxscore (12 jugadores, empates, cuartos) y lo guarda.

Lo propio de la planilla es lo que queda en medio: validar contra `TOTALES` (US-215), invertir local y visitante,
detectar el partido ya cargado y pasar cada fila de la planilla al jugador que le toco.

Dos pasos, como en la US-212:
- `preview()`: analiza sin guardar nada (AC1).
- `confirmar()`: guarda todo en una sola transaccion (AC3): o se importa la planilla entera o no queda nada.
"""

import logging
from collections.abc import Mapping, Sequence

from aplicacion.casos_uso.cargar_partido import CargarPartidoUseCase
from aplicacion.casos_uso.importar_lista_buena_fe import ImportarListaBuenaFeUseCase
from aplicacion.dtos.ingest_dto import (
    Diferencia,
    EquipoPlanillaDTO,
    FilaPlanillaDTO,
    IngestReportDTO,
    ListadoJugadoresDTO,
    PlanillaPartidoDTO,
    PreviewImportacionPartidoDTO,
    ResultadoImportacionListaDTO,
)
from aplicacion.dtos.partido_dto import BoxscoreDTO, CuartoDTO, EstadisticaInputDTO, PartidoDTO
from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from aplicacion.servicios.validar_totales import COLUMNAS, validar_totales
from dominio.entidades.partido import CAMPOS_OPCIONALES_BOXSCORE
from dominio.exceptions import DatoInvalidoError, PartidoYaCargadoError
from dominio.repositorios.partido_repositorio import PartidoRepositorio
from utils import fecha_iso, id_persistido

# logging de la biblioteca estandar: el correlation_id lo agrega el handler (US-110).
logger = logging.getLogger(__name__)

# Las columnas de la planilla que pasan tal cual al boxscore; `minutos` cambia de nombre (`minutosJugados`).
_CAMPOS_ESTADISTICA = (*(c for c in COLUMNAS if c != "minutos"), *CAMPOS_OPCIONALES_BOXSCORE)


def _equipos(planilla: PlanillaPartidoDTO, invertir: bool) -> tuple[EquipoPlanillaDTO, EquipoPlanillaDTO]:
    """Local y visitante. El titulo `A vs B` pone primero al local, pero es un supuesto: se puede invertir."""
    if invertir:
        return planilla.visitante, planilla.local
    return planilla.local, planilla.visitante


def _listado(planilla: PlanillaPartidoDTO, equipo: EquipoPlanillaDTO) -> ListadoJugadoresDTO:
    """Un equipo de la planilla visto como listado de jugadores, para importarlo como lista de buena fe."""
    return ListadoJugadoresDTO(
        club=equipo.club,
        categoria=planilla.categoria,
        ciudad=planilla.ciudad,
        competencia=planilla.competencia,
        temporada=planilla.temporada,
        organizador=planilla.organizador,
        anio=planilla.anio,
        nombres=tuple(fila.nombre for fila in equipo.jugadores),
    )


def _estadistica(fila: FilaPlanillaDTO, id_jugador: int) -> EstadisticaInputDTO:
    """La fila de un jugador de la planilla como estadistica de entrada de `CargarPartidoUseCase`."""
    return EstadisticaInputDTO(
        idJugador=id_jugador,
        minutosJugados=fila.minutos,
        **{campo: getattr(fila, campo) for campo in _CAMPOS_ESTADISTICA},
    )


def _boxscore(equipo: EquipoPlanillaDTO, resultado: ResultadoImportacionListaDTO) -> BoxscoreDTO:
    """El boxscore de un equipo: cada fila con el jugador que le asigno la importacion de su lista."""
    return BoxscoreDTO(
        idClub=resultado.id_club,
        estadisticas=[
            _estadistica(fila, id_jugador)
            for fila, id_jugador in zip(equipo.jugadores, resultado.ids_por_indice, strict=True)
        ],
    )


def _cuartos(cuartos: Sequence[tuple[int, int]], id_local: int, id_visitante: int) -> list[CuartoDTO]:
    """Pasa los puntos `(local, visitante)` de cada periodo a los `CuartoDTO` con el id de cada club."""
    return [
        cuarto
        for numero, (puntos_local, puntos_visitante) in enumerate(cuartos, start=1)
        for cuarto in (CuartoDTO(id_local, numero, puntos_local), CuartoDTO(id_visitante, numero, puntos_visitante))
    ]


def _validar_fecha(fecha: str) -> str:
    fecha_valida = fecha_iso(fecha)
    if fecha_valida is None:
        raise DatoInvalidoError(f"La fecha del partido tiene que tener formato AAAA-MM-DD (recibido: '{fecha}').")
    return fecha_valida


def _mensaje_diferencias(diferencias: Sequence[Diferencia]) -> str:
    detalle = "; ".join(f"{d.equipo}, columna {d.columna}: suma {d.suma:g}, TOTALES {d.total:g}" for d in diferencias)
    return f"La planilla no coincide con su fila TOTALES y no se importa ({detalle})."


class ImportarPlanillaPartidoUseCase:
    """Importa la planilla de un partido: los dos clubes, sus listas, sus jugadores y el boxscore (US-216)."""

    def __init__(
        self,
        importar_lista: ImportarListaBuenaFeUseCase,
        cargar_partido: CargarPartidoUseCase,
        repo_partido: PartidoRepositorio,
        unidad_de_trabajo: UnidadDeTrabajo,
    ) -> None:
        """
        Args:
            importar_lista (ImportarListaBuenaFeUseCase): Resuelve el club y los jugadores de cada equipo.
            cargar_partido (CargarPartidoUseCase): Valida y guarda el partido con su boxscore.
            repo_partido (PartidoRepositorio): Para buscar si el partido ya estaba cargado.
            unidad_de_trabajo (UnidadDeTrabajo): La misma que usan los otros dos casos de uso: sus transacciones
                quedan adentro de la de `confirmar()` y solo confirma la de afuera (F08).
        """
        self._importar_lista = importar_lista
        self._cargar_partido = cargar_partido
        self.repo_partido = repo_partido
        self._unidad_de_trabajo = unidad_de_trabajo

    def preview(
        self,
        planilla: PlanillaPartidoDTO,
        id_competencia: int,
        id_categoria: int,
        fecha: str | None = None,
        invertir: bool = False,
    ) -> PreviewImportacionPartidoDTO:
        """
        Analiza la planilla contra la base sin guardar nada (AC1).

        Args:
            planilla (PlanillaPartidoDTO): La planilla ya leida del Excel o el PDF.
            id_competencia (int): Competencia elegida por el usuario.
            id_categoria (int): Categoria elegida por el usuario.
            fecha (str | None): Fecha `AAAA-MM-DD` del partido, si ya se cargo: con ella se avisa si el partido ya
                esta en la base.
            invertir (bool): Toma al segundo club del titulo como local.

        Raises:
            DatoInvalidoError: Si la fecha no es valida o un nombre no tiene el formato `APELLIDOS, NOMBRES`.
            CompetenciaNoEncontradaError: Si la competencia no existe.
            CategoriaNoEncontradaError: Si la categoria no existe.

        Returns:
            PreviewImportacionPartidoDTO: Que se crearia en cada club, las diferencias contra `TOTALES` y si el
                partido ya esta cargado.
        """
        local, visitante = _equipos(planilla, invertir)
        vista_local = self._importar_lista.preview(_listado(planilla, local), id_competencia, id_categoria)
        vista_visitante = self._importar_lista.preview(_listado(planilla, visitante), id_competencia, id_categoria)
        ya_cargado = (
            fecha is not None
            and vista_local.id_club is not None
            and vista_visitante.id_club is not None
            and self._ya_cargado(
                id_competencia,
                id_categoria,
                _validar_fecha(fecha),
                {vista_local.id_club: local.totales.puntos, vista_visitante.id_club: visitante.totales.puntos},
            )
        )
        return PreviewImportacionPartidoDTO(
            local=vista_local,
            visitante=vista_visitante,
            diferencias=tuple(validar_totales(planilla)),
            ya_cargado=ya_cargado,
        )

    def confirmar(
        self,
        planilla: PlanillaPartidoDTO,
        id_competencia: int,
        id_categoria: int,
        fecha: str,
        invertir: bool = False,
        resoluciones_local: Mapping[int, int | None] | None = None,
        resoluciones_visitante: Mapping[int, int | None] | None = None,
        cuartos: Sequence[tuple[int, int]] = (),
    ) -> IngestReportDTO:
        """
        Importa la planilla en una sola transaccion: si algo falla, no queda nada guardado (AC3).

        Args:
            planilla (PlanillaPartidoDTO): La planilla ya leida del Excel o el PDF.
            id_competencia (int): Competencia elegida por el usuario.
            id_categoria (int): Categoria elegida por el usuario.
            fecha (str): Fecha `AAAA-MM-DD` del partido (la planilla no la trae). Tambien es la fecha de las
                inscripciones y los vinculos que se creen.
            invertir (bool): Toma al segundo club del titulo como local.
            resoluciones_local (Mapping[int, int | None] | None): Ambiguos del local, como en la US-212:
                `indice -> idJugador`, o `None` si es otro jugador y hay que darlo de alta.
            resoluciones_visitante (Mapping[int, int | None] | None): Lo mismo para el visitante.
            cuartos (Sequence[tuple[int, int]]): Puntos `(local, visitante)` de cada periodo, en orden y ya con la
                inversion aplicada. Opcionales, como en la carga manual.

        Raises:
            DatoInvalidoError: Si la fecha no es valida, la planilla no coincide con `TOTALES` (AC2), falta resolver
                un ambiguo o el boxscore no pasa las validaciones de `CargarPartidoUseCase`.
            PartidoYaCargadoError: Si el partido ya esta en la base (AC4).
            CuartosInconsistentesError: Si los cuartos no suman el resultado.

        Returns:
            IngestReportDTO: El partido guardado y lo que se hizo en cada club (AC5).
        """
        fecha_valida = _validar_fecha(fecha)
        diferencias = validar_totales(planilla)
        if diferencias:
            logger.warning(
                "Planilla de partido rechazada",
                extra={"evento": "planilla_partido_rechazada", "causa": "totales", "diferencias": len(diferencias)},
            )
            raise DatoInvalidoError(_mensaje_diferencias(diferencias))
        local, visitante = _equipos(planilla, invertir)

        with self._unidad_de_trabajo.transaccion():
            res_local = self._importar_equipo(
                planilla, local, id_competencia, id_categoria, fecha_valida, resoluciones_local
            )
            res_visitante = self._importar_equipo(
                planilla, visitante, id_competencia, id_categoria, fecha_valida, resoluciones_visitante
            )
            # Se mira con los ids reales, despues de importar las listas: si esta repetido, la transaccion
            # deshace tambien lo que se acaba de escribir.
            puntos = {res_local.id_club: local.totales.puntos, res_visitante.id_club: visitante.totales.puntos}
            if self._ya_cargado(id_competencia, id_categoria, fecha_valida, puntos):
                logger.warning(
                    "Planilla de partido rechazada",
                    extra={"evento": "planilla_partido_rechazada", "causa": "ya_cargado"},
                )
                raise PartidoYaCargadoError(
                    f"El partido {res_local.nombre_club} {local.totales.puntos} - {visitante.totales.puntos} "
                    f"{res_visitante.nombre_club} del {fecha_valida} ya está cargado en esa competencia y categoría."
                )
            partido = self._cargar_partido.ejecutar(
                PartidoDTO(
                    fecha=fecha_valida,
                    idCompetencia=id_competencia,
                    idCategoria=id_categoria,
                    idClubLocal=res_local.id_club,
                    idClubVisitante=res_visitante.id_club,
                    cuartos=_cuartos(cuartos, res_local.id_club, res_visitante.id_club),
                ),
                _boxscore(local, res_local),
                _boxscore(visitante, res_visitante),
            )

        reporte = IngestReportDTO(
            id_partido=id_persistido(partido.idPartido, "Partido"),
            local=res_local,
            visitante=res_visitante,
            ambiguos_resueltos=len(resoluciones_local or {}) + len(resoluciones_visitante or {}),
        )
        # Sin nombres de jugadores ni de clubes en el log (F02): solo ids y cantidades.
        logger.info(
            "Planilla de partido importada",
            extra={
                "evento": "planilla_partido_importada",
                "id_partido": reporte.id_partido,
                "jugadores_procesados": reporte.jugadores_procesados,
                "jugadores_creados": reporte.jugadores_creados,
                "jugadores_existentes": reporte.jugadores_existentes,
                "ambiguos_resueltos": reporte.ambiguos_resueltos,
            },
        )
        return reporte

    def _importar_equipo(
        self,
        planilla: PlanillaPartidoDTO,
        equipo: EquipoPlanillaDTO,
        id_competencia: int,
        id_categoria: int,
        fecha: str,
        resoluciones: Mapping[int, int | None] | None,
    ) -> ResultadoImportacionListaDTO:
        """Crea o completa la lista de buena fe del club con los jugadores de su bloque de la planilla."""
        listado = _listado(planilla, equipo)
        vista = self._importar_lista.preview(listado, id_competencia, id_categoria)
        return self._importar_lista.confirmar(
            listado,
            id_competencia,
            id_categoria,
            resoluciones_ambiguos=resoluciones,
            fecha_presentacion=fecha,
            # Dos filas de un boxscore son dos chicos aunque se llamen igual: cada repetido se da de alta.
            repetidos_son_otros=[r.indice for r in vista.repetidos],
        )

    def _ya_cargado(self, id_competencia: int, id_categoria: int, fecha: str, puntos: Mapping[int, int]) -> bool:
        """Si ya hay un partido de esos dos clubes ese dia, en ese torneo y con ese resultado (AC4).

        `puntos` lleva los de cada club por su id. El resultado cuenta porque la planilla no trae la fecha: a los
        partidos de un torneo viejo se les pone la misma, y dos clubes se cruzan mas de una vez.
        No importa quien fue local: la misma planilla importada una vez invertida es el mismo partido.
        """
        return any(
            p.idCompetencia == id_competencia
            and p.idCategoria == id_categoria
            and p.fecha == fecha
            and {p.idClubLocal, p.idClubVisitante} == puntos.keys()
            and {
                t.idClub: t.puntos for t in self.repo_partido.totales_por_partido(id_persistido(p.idPartido, "Partido"))
            }
            == puntos
            for p in self.repo_partido.buscar_por_club(next(iter(puntos))) or []
        )
