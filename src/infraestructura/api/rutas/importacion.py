"""Importar listas de buena fe y planillas de partido desde un archivo (US-207, US-212 y US-216).

Son tres pasos, y la API no recuerda nada entre uno y otro:

1. `lectura`: recibe el archivo y devuelve su contenido en JSON. No toca la base.
2. `vista-previa`: recibe ese JSON y dice que se crearia. Tampoco guarda nada.
3. Confirmar: recibe el mismo JSON con lo que eligio el usuario, y guarda todo o nada.
"""

from dataclasses import dataclass, field

from fastapi import APIRouter, UploadFile

from aplicacion.dtos.ingest_dto import (
    Diferencia,
    IngestReportDTO,
    ListadoJugadoresDTO,
    PlanillaPartidoDTO,
    PreviewImportacionListaDTO,
    PreviewImportacionPartidoDTO,
    ResultadoImportacionListaDTO,
)
from aplicacion.servicios.misma_planilla import misma_planilla
from aplicacion.servicios.validar_totales import con_totales_recalculados, validar_totales
from infraestructura.api.archivos import leer_archivo
from infraestructura.api.contexto import Deps
from infraestructura.ingest.lectores import LECTORES_LISTADO, LECTORES_PLANILLA, leer_listado, leer_planilla

router = APIRouter(prefix="/importacion", tags=["Importación"])


@dataclass
class VistaPreviaListaPedido:
    """`idClub` en `null`: se busca el club por el nombre que trae el archivo."""

    listado: ListadoJugadoresDTO
    idCompetencia: int
    idCategoria: int
    idClub: int | None = None


@dataclass
class ImportarListaPedido(VistaPreviaListaPedido):
    """`resoluciones` va de `indice` del ambiguo a `idJugador`, o a `null` si es otro jugador y hay que crearlo.

    `repetidos_son_otros` son los `indice` de los repetidos que son otra persona con el mismo nombre.
    """

    resoluciones: dict[int, int | None] = field(default_factory=dict)
    fecha_presentacion: str | None = None
    repetidos_son_otros: list[int] = field(default_factory=list)


@dataclass
class LecturaPlanillaRespuesta:
    """La planilla leida y donde no coincide con su fila TOTALES. Con diferencias no se puede importar asi."""

    planilla: PlanillaPartidoDTO
    diferencias: list[Diferencia]


@dataclass
class VistaPreviaPlanillaPedido:
    """`invertir`: el segundo club del titulo fue el local."""

    planilla: PlanillaPartidoDTO
    idCompetencia: int
    idCategoria: int
    fecha: str | None = None
    invertir: bool = False


@dataclass
class ImportarPlanillaPedido:
    """`cuartos` son los puntos `[local, visitante]` de cada periodo, ya con la inversion aplicada."""

    planilla: PlanillaPartidoDTO
    idCompetencia: int
    idCategoria: int
    fecha: str
    invertir: bool = False
    resoluciones_local: dict[int, int | None] = field(default_factory=dict)
    resoluciones_visitante: dict[int, int | None] = field(default_factory=dict)
    cuartos: list[tuple[int, int]] = field(default_factory=list)


# --- Listas de buena fe


@router.post("/listas/lectura")
def leer_archivo_de_lista(archivo: UploadFile) -> ListadoJugadoresDTO:
    """Lee el listado "Jugadores" de Gesdeportiva, en Excel o PDF."""
    return leer_archivo(archivo, leer_listado, LECTORES_LISTADO)


@router.post("/listas/vista-previa")
def previsualizar_lista(pedido: VistaPreviaListaPedido, deps: Deps) -> PreviewImportacionListaDTO:
    """Que jugadores son nuevos, existentes o ambiguos. No guarda nada."""
    return deps.importar_lista_uc.preview(pedido.listado, pedido.idCompetencia, pedido.idCategoria, pedido.idClub)


@router.post("/listas", status_code=201)
def importar_lista(pedido: ImportarListaPedido, deps: Deps) -> ResultadoImportacionListaDTO:
    return deps.importar_lista_uc.confirmar(
        pedido.listado,
        pedido.idCompetencia,
        pedido.idCategoria,
        resoluciones_ambiguos=pedido.resoluciones,
        id_club=pedido.idClub,
        fecha_presentacion=pedido.fecha_presentacion,
        repetidos_son_otros=pedido.repetidos_son_otros,
    )


# --- Planillas de partido


@router.post("/planillas/lectura")
def leer_archivo_de_planilla(archivo: UploadFile) -> LecturaPlanillaRespuesta:
    """Lee la planilla de un partido, en Excel o PDF. En una carga masiva se llama una vez por archivo."""
    planilla = leer_archivo(archivo, leer_planilla, LECTORES_PLANILLA)
    return LecturaPlanillaRespuesta(planilla, validar_totales(planilla))


@router.post("/planillas/recalculo")
def recalcular_totales(planilla: PlanillaPartidoDTO) -> PlanillaPartidoDTO:
    """La planilla con TOTALES igual a la suma de los jugadores. Puede cambiar el resultado: hay que avisarlo."""
    return con_totales_recalculados(planilla)


@router.post("/planillas/repetidas")
def buscar_repetidas(planillas: list[PlanillaPartidoDTO]) -> list[int | None]:
    """Para cada planilla de una tanda, la posicion de la primera que es el mismo partido, o `null`."""
    return [
        next((i for i, previa in enumerate(planillas[:posicion]) if misma_planilla(previa, planilla)), None)
        for posicion, planilla in enumerate(planillas)
    ]


@router.post("/planillas/vista-previa")
def previsualizar_planilla(pedido: VistaPreviaPlanillaPedido, deps: Deps) -> PreviewImportacionPartidoDTO:
    """Que se crearia en cada club y si el partido ya esta cargado. No guarda nada."""
    return deps.importar_planilla_uc.preview(
        pedido.planilla, pedido.idCompetencia, pedido.idCategoria, pedido.fecha, pedido.invertir
    )


@router.post("/planillas", status_code=201)
def importar_planilla(pedido: ImportarPlanillaPedido, deps: Deps) -> IngestReportDTO:
    """Guarda los dos clubes, sus listas, sus jugadores y el partido. Si algo falla, no queda nada."""
    return deps.importar_planilla_uc.confirmar(
        pedido.planilla,
        pedido.idCompetencia,
        pedido.idCategoria,
        pedido.fecha,
        invertir=pedido.invertir,
        resoluciones_local=pedido.resoluciones_local,
        resoluciones_visitante=pedido.resoluciones_visitante,
        cuartos=pedido.cuartos,
    )
