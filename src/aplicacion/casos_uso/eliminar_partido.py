import logging

from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.repositorios.partido_repositorio import PartidoRepositorio

# logging de la biblioteca estandar: el correlation_id lo agrega el handler (US-110).
logger = logging.getLogger(__name__)


class EliminarPartidoUseCase:
    """Elimina un partido cargado con su boxscore, cuartos y totales (US-114).

    Lo que se dio de alta del rival al cargarlo (inscripcion, lista, jugadores) se conserva: es informacion
    del club rival que sirve para los partidos siguientes.
    """

    def __init__(self, repo: PartidoRepositorio, unidad_de_trabajo: UnidadDeTrabajo):
        """
        Args:
            repo (PartidoRepositorio): Repositorio de partidos.
            unidad_de_trabajo (UnidadDeTrabajo): Transaccion de las escrituras (F08).
        """
        self.repo = repo
        self._unidad_de_trabajo = unidad_de_trabajo

    def ejecutar(self, id_partido: int) -> bool:
        """
        Args:
            id_partido (int): El partido a eliminar.

        Returns:
            bool: True si se elimino; False si no existia o fallo la base.
        """
        with self._unidad_de_trabajo.transaccion():
            eliminado = self.repo.eliminar(id_partido)
            logger.info(
                "Partido eliminado", extra={"evento": "partido_eliminado", "id_partido": id_partido, "ok": eliminado}
            )
            return eliminado
