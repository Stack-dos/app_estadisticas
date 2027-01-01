from collections import defaultdict
from itertools import combinations

from aplicacion.casos_uso.listar_jugadores_todos import a_dto
from aplicacion.dtos.jugador_dto import JugadorConClubDTO, ParDuplicadoDTO
from aplicacion.servicios.identificador_jugadores import clave_nombre
from dominio.repositorios.jugador_repositorio import JugadorRepositorio


class ListarJugadoresDuplicadosUseCase:
    """Busca jugadores que se llaman igual y podrian ser la misma persona (US-234). No detecta errores de tipeo."""

    def __init__(self, repo: JugadorRepositorio):
        """
        Args:
            repo (JugadorRepositorio): Repositorio de jugadores.
        """
        self.repo = repo

    def ejecutar(self) -> list[ParDuplicadoDTO]:
        """
        Returns:
            list[ParDuplicadoDTO]: Cada par con el mismo nombre (`clave_nombre`), por apellido. No estan los que
                jugaron un mismo partido: son dos personas.
        """
        por_nombre: dict[str, list[JugadorConClubDTO]] = defaultdict(list)
        for fila in self.repo.listar_con_club_actual():
            por_nombre[clave_nombre(fila.jugador.nombre, fila.jugador.apellido)].append(a_dto(fila))
        return [
            ParDuplicadoDTO(uno, otro)
            for iguales in por_nombre.values()
            for uno, otro in combinations(iguales, 2)
            if not self.repo.partidos_en_comun(uno.id, otro.id)
        ]
