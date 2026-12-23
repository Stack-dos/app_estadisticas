import logging

from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.exceptions import JugadorEnUsoError, JugadorNoEncontradoError
from dominio.repositorios.jugador_repositorio import JugadorRepositorio

# logging de la biblioteca estandar: el correlation_id lo agrega el handler (US-110).
logger = logging.getLogger(__name__)


class EliminarJugadorUseCase:
    """Elimina un jugador siempre que no tenga partidos cargados ni figure en listas de buena fe."""

    def __init__(self, repo: JugadorRepositorio, unidad_de_trabajo: UnidadDeTrabajo):
        """Inicializa el caso de uso para eliminar un jugador.

        Args:
            repo (JugadorRepositorio): Repositorio de jugadores.
            unidad_de_trabajo (UnidadDeTrabajo): Transaccion de las escrituras (F08).
        """
        self.repo = repo
        self._unidad_de_trabajo = unidad_de_trabajo

    def ejecutar(self, id_jugador: int) -> bool:
        """Elimina un jugador de la base si no tiene actividad deportiva asociada.

        Args:
            id_jugador (int): ID del jugador a eliminar.

        Raises:
            JugadorNoEncontradoError: Si el jugador no existe.
            JugadorEnUsoError: Si tiene partidos cargados o figura en alguna lista de buena fe.

        Returns:
            bool: True si se elimino correctamente, False si fallo al borrar en el repositorio.
        """
        with self._unidad_de_trabajo.transaccion():
            if self.repo.buscar_por_id(id_jugador) is None:
                raise JugadorNoEncontradoError(f"No existe un jugador con idJugador={id_jugador}")

            if self.repo.jugador_en_uso(id_jugador):
                raise JugadorEnUsoError(
                    f"No se puede eliminar el jugador (idJugador={id_jugador}) "
                    "porque tiene partidos cargados o figura en listas de buena fe"
                )

            eliminado = self.repo.eliminar(id_jugador)
            logger.info(
                "Jugador eliminado", extra={"evento": "jugador_eliminado", "id_jugador": id_jugador, "ok": eliminado}
            )
            return eliminado
