from aplicacion.dtos.partido_dto import LiderClubDTO
from dominio.repositorios.partido_repositorio import PartidoRepositorio


class ListarLideresClubUseCase:
    """Lista los totales de cada jugador del club, para los rankings de la pantalla de Inicio (US-113)."""

    def __init__(self, repo: PartidoRepositorio):
        """Inicializa el caso de uso con el repositorio de partidos.

        Args:
            repo (PartidoRepositorio): Repositorio de partidos.
        """
        self.repo = repo

    def ejecutar(self, id_club: int) -> list[LiderClubDTO]:
        """Devuelve a todos los que jugaron: el mejor en triples puede no estar entre los que mas puntos hacen.

        Args:
            id_club (int): ID del club activo.

        Returns:
            list[LiderClubDTO]: De mayor a menor promedio de puntos (lista vacia si el club no tiene partidos).
        """
        return [
            LiderClubDTO(
                idJugador=lider.idJugador,
                nombreJugador=lider.nombreJugador,
                partidosJugados=lider.partidosJugados,
                puntos=lider.puntos,
                t2c=lider.t2c,
                t2l=lider.t2l,
                t3c=lider.t3c,
                t3l=lider.t3l,
                t1c=lider.t1c,
                t1l=lider.t1l,
                rebotesOf=lider.rebotesOf,
                rebotesDef=lider.rebotesDef,
                asistencias=lider.asistencias,
                faltasCometidas=lider.faltasCometidas,
                minutos=lider.minutos,
                ultimosPuntos=lider.ultimosPuntos,
            )
            for lider in self.repo.lideres_por_club(id_club)
        ]
