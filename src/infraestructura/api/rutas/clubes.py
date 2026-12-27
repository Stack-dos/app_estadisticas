"""Clubes propios y rivales (US-106 y US-114)."""

from dataclasses import dataclass

from fastapi import APIRouter

from aplicacion.dtos.club_dto import ClubDTO, CrearClubDTO, RenombrarClubDTO
from aplicacion.dtos.competencia_dto import InscripcionDTO
from aplicacion.dtos.jugador_dto import CrearJugadorDTO, JugadorDTO
from infraestructura.api.contexto import Deps, UsuarioActual
from infraestructura.api.resultados import eliminado, guardado

router = APIRouter(prefix="/clubes", tags=["Clubes"])


@dataclass
class JugadorNuevoPedido:
    """Un jugador nuevo y desde cuando esta en el club."""

    nombre: str
    apellido: str
    fechaDesde: str
    anioNacimiento: int | None = None


@router.get("")
def listar_clubes(deps: Deps) -> list[ClubDTO]:
    """Todos los clubes, propios y rivales."""
    return deps.listar_clubes_todos_uc.ejecutar()


@router.get("/propios")
def listar_clubes_propios(usuario: UsuarioActual, deps: Deps) -> list[ClubDTO]:
    """Los clubes del usuario logueado: los que puede elegir como club activo."""
    return deps.listar_clubes_uc.ejecutar(usuario.idUsuario)


@router.get("/rivales")
def listar_clubes_rivales(deps: Deps) -> list[ClubDTO]:
    """Los clubes que no son de ningun usuario: se crean al cargar o importar partidos."""
    return deps.listar_clubes_rivales_uc.ejecutar()


@router.post("", status_code=201)
def crear_club(datos: CrearClubDTO, usuario: UsuarioActual, deps: Deps) -> ClubDTO:
    """Crea un club propio del usuario logueado. No lo deja como club activo."""
    return guardado(deps.crear_club_uc.ejecutar(datos, usuario.idUsuario), "el club")


@router.put("/{id_club}")
def renombrar_club(id_club: int, datos: CrearClubDTO, deps: Deps) -> ClubDTO:
    """Corrige el nombre de un club rival. El de un club propio no se cambia por aca (409)."""
    return guardado(deps.renombrar_club_uc.ejecutar(RenombrarClubDTO(id_club, datos.nombre)), "el club")


@router.delete("/{id_club}", status_code=204)
def eliminar_club(id_club: int, deps: Deps) -> None:
    """Elimina un club rival sin partidos, con sus inscripciones y listas. Sus jugadores quedan."""
    eliminado(deps.eliminar_club_uc.ejecutar(id_club), "ese club")


@router.get("/{id_club}/jugadores")
def listar_plantel(id_club: int, deps: Deps) -> list[JugadorDTO]:
    """Los jugadores con vinculo vigente en el club."""
    return deps.listar_jugadores_club_uc.ejecutar(id_club)


@router.post("/{id_club}/jugadores", status_code=201)
def crear_jugador_en_club(id_club: int, datos: JugadorNuevoPedido, deps: Deps) -> JugadorDTO:
    """Da de alta un jugador y lo suma al club: se guardan las dos cosas o ninguna."""
    jugador = CrearJugadorDTO(datos.nombre, datos.apellido, datos.anioNacimiento)
    return deps.crear_jugador_en_club_uc.ejecutar(jugador, id_club, datos.fechaDesde)


@router.get("/{id_club}/inscripciones")
def listar_inscripciones_club(id_club: int, deps: Deps) -> list[InscripcionDTO]:
    return deps.listar_inscripciones_uc.ejecutar(id_club)
