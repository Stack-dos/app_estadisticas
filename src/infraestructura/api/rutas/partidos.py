"""Partidos: lista, detalle, carga manual, edicion y lideres del club (US-108, US-113, US-114 y US-232)."""

from dataclasses import dataclass, replace

from fastapi import APIRouter

from aplicacion.casos_uso.listar_lideres_club import LIMITE_LIDERES
from aplicacion.dtos.partido_dto import (
    BoxscoreDTO,
    BoxscoreFilaDTO,
    LiderClubDTO,
    PartidoDTO,
    PartidoResumenDTO,
    TotalesEquipoDTO,
    TotalesEquipoFilaDTO,
)
from dominio.exceptions import DatoInvalidoError
from infraestructura.api.contexto import Deps
from infraestructura.api.resultados import eliminado, encontrado
from infraestructura.composicion import Dependencias

router = APIRouter(tags=["Partidos"])

ESE_PARTIDO = "ese partido"


@dataclass
class CargarPartidoPedido:
    """Un partido con sus estadisticas.

    El rival va en `rival_boxscore` (si se tiene su planilla) o en `rival_totales`, nunca en los dos. Si todavia no
    existe, su id es 0 en todo el pedido y su nombre va en `nombre_rival_nuevo`: se crea junto con el partido.
    """

    partido: PartidoDTO
    boxscore_propio: BoxscoreDTO
    rival_boxscore: BoxscoreDTO | None = None
    rival_totales: TotalesEquipoDTO | None = None
    nombre_rival_nuevo: str | None = None

    def rival(self) -> BoxscoreDTO | TotalesEquipoDTO:
        """El rival en la forma en que vino.

        Son dos campos y no uno con los dos tipos: asi no hay que adivinar cual es mirando que datos trae.
        """
        if self.rival_boxscore is not None and self.rival_totales is None:
            return self.rival_boxscore
        if self.rival_totales is not None and self.rival_boxscore is None:
            return self.rival_totales
        raise DatoInvalidoError("El rival se carga con su planilla o con sus totales: mandá uno de los dos.")


def _guardar(pedido: CargarPartidoPedido, id_partido: int | None, deps: Dependencias) -> PartidoDTO:
    """Guarda el partido con el id de la ruta: el que venga en el cuerpo no se tiene en cuenta."""
    partido = replace(pedido.partido, idPartido=id_partido)
    return deps.cargar_partido_uc.ejecutar(partido, pedido.boxscore_propio, pedido.rival(), pedido.nombre_rival_nuevo)


@router.get("/partidos")
def listar_partidos(deps: Deps, idClub: int | None = None) -> list[PartidoResumenDTO]:
    """Los partidos de un club, o los de todos si no se manda `idClub`."""
    return deps.listar_partidos_uc.ejecutar(idClub)


@router.post("/partidos", status_code=201)
def cargar_partido(pedido: CargarPartidoPedido, deps: Deps) -> PartidoDTO:
    """Guarda el partido, los boxscores y lo que haga falta del rival, todo junto o nada."""
    return _guardar(pedido, None, deps)


@router.get("/partidos/{id_partido}")
def ver_partido(id_partido: int, deps: Deps) -> PartidoDTO:
    """Los datos del partido y sus puntos por cuarto. Las estadisticas van aparte."""
    return encontrado(deps.obtener_partido_uc.ejecutar(id_partido), ESE_PARTIDO)


@router.put("/partidos/{id_partido}")
def editar_partido(id_partido: int, pedido: CargarPartidoPedido, deps: Deps) -> PartidoDTO:
    """Reemplaza el partido entero, con las mismas validaciones que al cargarlo."""
    encontrado(deps.obtener_partido_uc.ejecutar(id_partido), ESE_PARTIDO)
    return _guardar(pedido, id_partido, deps)


@router.delete("/partidos/{id_partido}", status_code=204)
def eliminar_partido(id_partido: int, deps: Deps) -> None:
    eliminado(deps.eliminar_partido_uc.ejecutar(id_partido), ESE_PARTIDO)


@router.get("/partidos/{id_partido}/boxscore")
def ver_boxscore(id_partido: int, deps: Deps) -> list[BoxscoreFilaDTO]:
    """Una fila por jugador, de los dos equipos. Vacia si no hay estadisticas individuales."""
    return deps.obtener_boxscore_uc.ejecutar(id_partido)


@router.get("/partidos/{id_partido}/totales")
def ver_totales(id_partido: int, deps: Deps) -> list[TotalesEquipoFilaDTO]:
    """Una fila por equipo. `origen` dice si salen de sus jugadores o se cargaron a mano."""
    return deps.obtener_totales_uc.ejecutar(id_partido)


@router.get("/clubes/{id_club}/lideres")
def listar_lideres(id_club: int, deps: Deps, limite: int = LIMITE_LIDERES) -> list[LiderClubDTO]:
    """Los jugadores del club con mejor promedio de puntos, de mayor a menor."""
    return deps.listar_lideres_uc.ejecutar(id_club, limite)
