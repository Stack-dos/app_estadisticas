from dataclasses import asdict

from aplicacion.dtos.partido_dto import BoxscoreFilaDTO
from dominio.repositorios.partido_repositorio import PartidoRepositorio


class ObtenerBoxscoreJugadorUseCase:
    """Consulta lo que hizo un jugador en cada partido, para su ficha (US-408)."""

    def __init__(self, repo: PartidoRepositorio):
        """Inicializa el caso de uso con el repositorio de partidos.

        Args:
            repo (PartidoRepositorio): Repositorio de partidos.
        """
        self.repo = repo

    def ejecutar(self, id_jugador: int) -> list[BoxscoreFilaDTO]:
        """Devuelve una fila por partido, en cualquier club.

        Args:
            id_jugador (int): ID del jugador a consultar.

        Returns:
            list[BoxscoreFilaDTO]: Del partido mas antiguo al mas reciente (lista vacia si no jugo ninguno).
        """
        return [BoxscoreFilaDTO(**asdict(fila)) for fila in self.repo.boxscore_por_jugador(id_jugador)]
