import logging
from dataclasses import replace

from aplicacion.dtos.jugador_dto import JugadorDTO, VistaPreviaFusionDTO
from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.entidades.jugador import Jugador, fusionar_vinculos
from dominio.exceptions import DatoInvalidoError, JugadoresConPartidoEnComunError, JugadorNoEncontradoError
from dominio.repositorios.jugador_repositorio import JugadorRepositorio

# logging de la biblioteca estandar: el correlation_id lo agrega el handler (US-110).
logger = logging.getLogger(__name__)


class FusionarJugadoresUseCase:
    """Junta en uno solo a dos jugadores que son la misma persona (US-234)."""

    def __init__(self, repo: JugadorRepositorio, unidad_de_trabajo: UnidadDeTrabajo):
        """
        Args:
            repo (JugadorRepositorio): Repositorio de jugadores.
            unidad_de_trabajo (UnidadDeTrabajo): Transaccion de las escrituras (F08).
        """
        self.repo = repo
        self._unidad_de_trabajo = unidad_de_trabajo

    def vista_previa(self, id_queda: int, id_absorbido: int) -> VistaPreviaFusionDTO:
        """
        Dice que pasaria al fusionar, sin cambiar nada.

        Args:
            id_queda (int): Jugador que queda.
            id_absorbido (int): Jugador que desaparece.

        Raises:
            DatoInvalidoError: Si es el mismo jugador.
            JugadorNoEncontradoError: Si alguno no existe.

        Returns:
            VistaPreviaFusionDTO: Lo que se mueve y lo que lo impide.
        """
        self._buscar(id_queda, id_absorbido)
        partidos, listas = self.repo.contar_a_mover(id_queda, id_absorbido)
        club, otro_club = self.repo.club_activo(id_queda), self.repo.club_activo(id_absorbido)
        deja = club is not None and otro_club is not None and club.idClub != otro_club.idClub
        return VistaPreviaFusionDTO(
            partidos=partidos,
            vinculos=len(self.repo.historial_vinculos(id_absorbido)),
            listas=listas,
            partidos_en_comun=self.repo.partidos_en_comun(id_queda, id_absorbido),
            club_que_deja=otro_club.nombre if deja and otro_club else None,
        )

    def ejecutar(self, id_queda: int, id_absorbido: int) -> JugadorDTO:
        """
        Pasa partidos, vinculos y listas al que queda y elimina al otro. Si algo falla, no cambia nada.

        El que queda conserva su nombre. Su año de nacimiento se completa con el del absorbido si no lo tenia.

        Args:
            id_queda (int): Jugador que queda.
            id_absorbido (int): Jugador que desaparece.

        Raises:
            DatoInvalidoError: Si es el mismo jugador.
            JugadorNoEncontradoError: Si alguno no existe.
            JugadoresConPartidoEnComunError: Si los dos jugaron un mismo partido.

        Returns:
            JugadorDTO: El jugador que queda.
        """
        with self._unidad_de_trabajo.transaccion():
            queda, absorbido = self._buscar(id_queda, id_absorbido)
            en_comun = self.repo.partidos_en_comun(id_queda, id_absorbido)
            if en_comun:
                raise JugadoresConPartidoEnComunError(
                    f"No se pueden fusionar porque los dos jugaron el mismo partido ({'; '.join(en_comun)})."
                )
            vinculos = fusionar_vinculos(
                self.repo.historial_vinculos(id_queda), self.repo.historial_vinculos(id_absorbido)
            )
            self.repo.fusionar(id_queda, id_absorbido, vinculos)
            if queda.anioNacimiento is None and absorbido.anioNacimiento is not None:
                queda = replace(queda, anioNacimiento=absorbido.anioNacimiento)
                self.repo.actualizar(queda)
        logger.info(
            "Jugadores fusionados",
            extra={"evento": "jugadores_fusionados", "id_jugador": id_queda, "id_absorbido": id_absorbido},
        )
        return JugadorDTO(
            nombre_completo=queda.nombre_completo,
            id=id_queda,
            anioNacimiento=queda.anioNacimiento,
            nombre=queda.nombre,
            apellido=queda.apellido,
        )

    def _buscar(self, id_queda: int, id_absorbido: int) -> tuple[Jugador, Jugador]:
        """Los dos jugadores, o el error que corresponda."""
        if id_queda == id_absorbido:
            raise DatoInvalidoError("Elegí dos jugadores distintos para fusionar.")
        queda, absorbido = self.repo.buscar_por_id(id_queda), self.repo.buscar_por_id(id_absorbido)
        if queda is None or absorbido is None:
            falta = id_queda if queda is None else id_absorbido
            raise JugadorNoEncontradoError(f"No existe un jugador con idJugador={falta}")
        return queda, absorbido
