import logging

from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.exceptions import ClubEnUsoError
from dominio.repositorios.club_repositorio import ClubRepositorio

# logging de la biblioteca estandar: el correlation_id lo agrega el handler (US-110).
logger = logging.getLogger(__name__)


class EliminarClubUseCase:
    """Elimina un club rival que no jugo ningun partido cargado (US-114).

    Su inscripcion, lista de buena fe y vinculos con jugadores caen en cascada; los jugadores quedan.
    """

    def __init__(self, repo: ClubRepositorio, unidad_de_trabajo: UnidadDeTrabajo):
        """
        Args:
            repo (ClubRepositorio): Repositorio de clubes.
            unidad_de_trabajo (UnidadDeTrabajo): Transaccion de las escrituras (F08).
        """
        self.repo = repo
        self._unidad_de_trabajo = unidad_de_trabajo

    def ejecutar(self, id_club: int) -> bool:
        """
        Args:
            id_club (int): El club a eliminar.

        Raises:
            ClubEnUsoError: Si tiene partidos cargados o es el club propio de algun usuario.

        Returns:
            bool: True si se elimino; False si no existia o fallo la base.
        """
        with self._unidad_de_trabajo.transaccion():
            if self.repo.tiene_usuarios(id_club):
                raise ClubEnUsoError("Ese club es propio de un entrenador: no se elimina desde la lista de rivales.")
            if self.repo.tiene_partidos(id_club):
                raise ClubEnUsoError("El club tiene partidos cargados. Si el nombre está mal, renombralo.")
            eliminado = self.repo.eliminar(id_club)
            logger.info("Club eliminado", extra={"evento": "club_eliminado", "id_club": id_club, "ok": eliminado})
            return eliminado
