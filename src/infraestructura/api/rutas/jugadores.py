"""Jugadores y sus vinculos con los clubes (US-112)."""

from dataclasses import dataclass

from fastapi import APIRouter

from aplicacion.dtos.club_dto import DesvincularJugadorDTO, VincularJugadorClubDTO, VinculoDTO
from aplicacion.dtos.jugador_dto import (
    CrearJugadorDTO,
    EditarJugadorDTO,
    JugadorConClubDTO,
    JugadorDTO,
    ParDuplicadoDTO,
    VistaPreviaFusionDTO,
)
from aplicacion.dtos.partido_dto import BoxscoreFilaDTO
from infraestructura.api.contexto import Deps
from infraestructura.api.resultados import eliminado, guardado

router = APIRouter(prefix="/jugadores", tags=["Jugadores"])


@dataclass
class VincularPedido:
    idClub: int
    fechaDesde: str


@dataclass
class CerrarVinculoPedido:
    fechaHasta: str


@dataclass
class FusionPedido:
    idAbsorbido: int


@router.get("")
def listar_jugadores(deps: Deps) -> list[JugadorConClubDTO]:
    """Todos los jugadores con su club actual (`null` si no tienen)."""
    return deps.listar_jugadores_todos_uc.ejecutar()


@router.get("/busqueda")
def buscar_jugadores(texto: str, deps: Deps) -> list[JugadorDTO]:
    """Por nombre y apellido, sin importar tildes. Sirve para avisar de un homonimo antes de dar de alta."""
    return deps.buscar_jugadores_uc.ejecutar(texto)


@router.get("/duplicados")
def listar_duplicados(deps: Deps) -> list[ParDuplicadoDTO]:
    """Pares que podrian ser la misma persona: se llaman igual o, dentro de un mismo club, parecido."""
    return deps.listar_jugadores_duplicados_uc.ejecutar()


@router.post("", status_code=201)
def registrar_jugador(datos: CrearJugadorDTO, deps: Deps) -> JugadorDTO:
    """Da de alta un jugador sin club. Para sumarlo a uno, despues se crea su vinculo."""
    return guardado(deps.registrar_jugador_uc.ejecutar(datos), "el jugador")


@router.put("/{id_jugador}")
def editar_jugador(id_jugador: int, datos: CrearJugadorDTO, deps: Deps) -> JugadorDTO:
    dto = EditarJugadorDTO(id_jugador, datos.nombre, datos.apellido, datos.anioNacimiento)
    return guardado(deps.editar_jugador_uc.ejecutar(dto), "el jugador")


@router.delete("/{id_jugador}", status_code=204)
def eliminar_jugador(id_jugador: int, deps: Deps) -> None:
    """Solo si no tiene partidos ni figura en una lista de buena fe (409)."""
    eliminado(deps.eliminar_jugador_uc.ejecutar(id_jugador), "ese jugador")


@router.get("/{id_jugador}/boxscore")
def ver_boxscore_de_jugador(id_jugador: int, deps: Deps) -> list[BoxscoreFilaDTO]:
    """Lo que hizo en cada partido, del mas antiguo al mas reciente. Vacia si todavia no jugo."""
    return deps.obtener_boxscore_jugador_uc.ejecutar(id_jugador)


@router.post("/{id_jugador}/vinculo", status_code=201)
def vincular_jugador(id_jugador: int, datos: VincularPedido, deps: Deps) -> VinculoDTO:
    """Suma el jugador a un club desde una fecha. Si ya esta en otro, primero hay que darlo de baja (409)."""
    dto = VincularJugadorClubDTO(id_jugador, datos.idClub, datos.fechaDesde)
    return guardado(deps.vincular_jugador_uc.ejecutar(dto), "el vínculo del jugador")


@router.post("/{id_jugador}/vinculo/cierre")
def desvincular_jugador(id_jugador: int, datos: CerrarVinculoPedido, deps: Deps) -> VinculoDTO:
    """Da de baja al jugador de su club actual. No es un DELETE: el vinculo queda en la historia, con su fecha."""
    dto = DesvincularJugadorDTO(id_jugador, datos.fechaHasta)
    return guardado(deps.desvincular_jugador_uc.ejecutar(dto), "la baja del jugador")


@router.get("/{id_jugador}/fusion")
def ver_fusion(id_jugador: int, idAbsorbido: int, deps: Deps) -> VistaPreviaFusionDTO:
    """Que pasaria al fusionar, sin hacerlo. El del path es el que queda."""
    return deps.fusionar_jugadores_uc.vista_previa(id_jugador, idAbsorbido)


@router.post("/{id_jugador}/fusion")
def fusionar_jugadores(id_jugador: int, datos: FusionPedido, deps: Deps) -> JugadorDTO:
    """Pasa todo lo del absorbido al del path y lo elimina. Si jugaron un mismo partido, no se puede (409)."""
    return deps.fusionar_jugadores_uc.ejecutar(id_jugador, datos.idAbsorbido)
