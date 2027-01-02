"""Competencias, categorias, inscripciones y listas de buena fe (US-107 y US-113)."""

from dataclasses import dataclass

from fastapi import APIRouter

from aplicacion.dtos.categoria_dto import CategoriaDTO, CrearCategoriaDTO
from aplicacion.dtos.competencia_dto import (
    CategoriaCompetenciaDTO,
    CompetenciaDTO,
    CrearCompetenciaDTO,
    InscribirClubDTO,
    InscripcionDTO,
)
from aplicacion.dtos.jugador_dto import JugadorDTO
from aplicacion.dtos.lista_buena_fe_dto import (
    AgregarJugadoresListaDTO,
    JugadorEnListaDTO,
    QuitarJugadorListaDTO,
    ResultadoAgregarJugadoresDTO,
)
from infraestructura.api.contexto import Deps
from infraestructura.api.resultados import eliminado, guardado

competencias = APIRouter(prefix="/competencias", tags=["Competencias"])
categorias = APIRouter(prefix="/categorias", tags=["Categorías"])
inscripciones = APIRouter(prefix="/inscripciones", tags=["Inscripciones y listas de buena fe"])


@dataclass
class AgregarJugadoresPedido:
    idJugadores: list[int]


@dataclass
class CambiarCategoriasPedido:
    idCategorias: list[int]


@dataclass
class ListaVaciadaRespuesta:
    quitados: int


# --- Competencias


@competencias.get("")
def listar_competencias(deps: Deps) -> list[CompetenciaDTO]:
    return deps.listar_competencias_uc.ejecutar()


@competencias.post("", status_code=201)
def crear_competencia(datos: CrearCompetenciaDTO, deps: Deps) -> CompetenciaDTO:
    """Crea la competencia y habilita sus categorias, todo junto o nada."""
    return guardado(deps.crear_competencia_uc.ejecutar(datos), "la competencia")


@competencias.delete("/{id_competencia}", status_code=204)
def eliminar_competencia(id_competencia: int, deps: Deps) -> None:
    """Solo si no tiene inscripciones ni partidos (409)."""
    eliminado(deps.eliminar_competencia_uc.ejecutar(id_competencia), "esa competencia")


@competencias.get("/{id_competencia}/categorias")
def listar_categorias_de_competencia(id_competencia: int, deps: Deps) -> list[CategoriaDTO]:
    return deps.listar_categorias_comp_uc.ejecutar(id_competencia)


@competencias.put("/{id_competencia}/categorias")
def cambiar_categorias(id_competencia: int, datos: CambiarCategoriasPedido, deps: Deps) -> list[CategoriaDTO]:
    """Deja habilitadas las categorias pedidas, todo junto o nada (409 si una a quitar tiene inscriptos)."""
    return deps.cambiar_categorias_comp_uc.ejecutar(id_competencia, datos.idCategorias)


@competencias.post("/{id_competencia}/categorias/{id_categoria}", status_code=201)
def habilitar_categoria(id_competencia: int, id_categoria: int, deps: Deps) -> CategoriaCompetenciaDTO:
    dto = CategoriaCompetenciaDTO(id_competencia, id_categoria)
    return guardado(deps.habilitar_categoria_uc.ejecutar(dto), "la categoría de la competencia")


@competencias.delete("/{id_competencia}/categorias/{id_categoria}", status_code=204)
def quitar_categoria(id_competencia: int, id_categoria: int, deps: Deps) -> None:
    """Solo si no tiene clubes inscriptos (409)."""
    dto = CategoriaCompetenciaDTO(id_competencia, id_categoria)
    guardado(deps.quitar_categoria_uc.ejecutar(dto), "el cambio de categorías")


# --- Categorias


@categorias.get("")
def listar_categorias(deps: Deps) -> list[CategoriaDTO]:
    """El catalogo completo, comun a todas las competencias."""
    return deps.listar_categorias_uc.ejecutar()


@categorias.post("", status_code=201)
def crear_categoria(datos: CrearCategoriaDTO, deps: Deps) -> CategoriaDTO:
    return guardado(deps.crear_categoria_uc.ejecutar(datos), "la categoría")


@categorias.delete("/{id_categoria}", status_code=204)
def eliminar_categoria(id_categoria: int, deps: Deps) -> None:
    """Solo si ninguna competencia la usa (409)."""
    eliminado(deps.eliminar_categoria_uc.ejecutar(id_categoria), "esa categoría")


# --- Inscripciones y su lista de buena fe (cada inscripcion tiene una sola)


@inscripciones.post("", status_code=201)
def inscribir_club(datos: InscribirClubDTO, deps: Deps) -> InscripcionDTO:
    """Inscribe un club en una competencia y categoria, con su lista de buena fe vacia."""
    return guardado(deps.inscribir_club_uc.ejecutar(datos), "la inscripción")


@inscripciones.delete("/{id_inscripcion}", status_code=204)
def eliminar_inscripcion(id_inscripcion: int, deps: Deps) -> None:
    """Da de baja la inscripcion y su lista, si el club no jugo partidos en ella (409)."""
    eliminado(deps.eliminar_inscripcion_uc.ejecutar(id_inscripcion), "esa inscripción")


@inscripciones.get("/{id_inscripcion}/jugadores")
def listar_lista_buena_fe(id_inscripcion: int, deps: Deps) -> list[JugadorDTO]:
    return deps.listar_lista_uc.ejecutar(id_inscripcion)


@inscripciones.post("/{id_inscripcion}/jugadores")
def agregar_jugadores_a_lista(
    id_inscripcion: int, datos: AgregarJugadoresPedido, deps: Deps
) -> ResultadoAgregarJugadoresDTO:
    """Agrega los que se pueda. Da 200 aunque alguno no entre: `rechazados` dice cual y por que."""
    return deps.agregar_jugadores_lista_uc.ejecutar(AgregarJugadoresListaDTO(id_inscripcion, datos.idJugadores))


@inscripciones.delete("/{id_inscripcion}/jugadores")
def vaciar_lista_buena_fe(id_inscripcion: int, deps: Deps) -> ListaVaciadaRespuesta:
    """Quita a todos los jugadores de la lista. Siguen en el club."""
    return ListaVaciadaRespuesta(quitados=guardado(deps.vaciar_lista_uc.ejecutar(id_inscripcion), "la lista vacía"))


@inscripciones.delete("/{id_inscripcion}/jugadores/{id_jugador}")
def quitar_jugador_de_lista(id_inscripcion: int, id_jugador: int, deps: Deps) -> JugadorEnListaDTO:
    dto = QuitarJugadorListaDTO(id_inscripcion, id_jugador)
    return guardado(deps.quitar_jugador_lista_uc.ejecutar(dto), "la lista sin ese jugador")
