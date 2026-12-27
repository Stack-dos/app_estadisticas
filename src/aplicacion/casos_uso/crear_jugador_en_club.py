from aplicacion.casos_uso.registrar_jugador import RegistrarJugadorUseCase
from aplicacion.casos_uso.vincular_jugador_club import VincularJugadorAClubUseCase
from aplicacion.dtos.club_dto import VincularJugadorClubDTO
from aplicacion.dtos.jugador_dto import CrearJugadorDTO, JugadorDTO
from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.repositorios.persistencia_error import PersistenciaError


class CrearJugadorEnClubUseCase:
    """Da de alta un jugador y lo suma a un club (US-238). Se guardan las dos cosas o ninguna."""

    def __init__(
        self,
        registrar_uc: RegistrarJugadorUseCase,
        vincular_uc: VincularJugadorAClubUseCase,
        unidad_de_trabajo: UnidadDeTrabajo,
    ):
        """
        Args:
            registrar_uc (RegistrarJugadorUseCase): Crea el jugador.
            vincular_uc (VincularJugadorAClubUseCase): Lo suma al club.
            unidad_de_trabajo (UnidadDeTrabajo): La transaccion que abarca a los dos.
        """
        self._registrar_uc = registrar_uc
        self._vincular_uc = vincular_uc
        self._unidad_de_trabajo = unidad_de_trabajo

    def ejecutar(self, datos: CrearJugadorDTO, idClub: int, fechaDesde: str) -> JugadorDTO:
        """
        Args:
            datos (CrearJugadorDTO): Nombre, apellido y año de nacimiento.
            idClub (int): El club al que se suma.
            fechaDesde (str): Desde cuando, en formato AAAA-MM-DD.

        Raises:
            DatoInvalidoError: Si un dato del jugador o la fecha no sirven.
            ClubNoEncontradoError: Si el club no existe.
            PersistenciaError: Si la base no pudo guardar.

        Returns:
            JugadorDTO: El jugador creado, que ya es parte del club.
        """
        with self._unidad_de_trabajo.transaccion():
            jugador = self._registrar_uc.ejecutar(datos)
            # Se lanza en vez de devolver None: solo una excepcion deshace lo que ya se escribio
            if jugador is None:
                raise PersistenciaError("No se pudo guardar el jugador.")
            if self._vincular_uc.ejecutar(VincularJugadorClubDTO(jugador.id, idClub, fechaDesde)) is None:
                raise PersistenciaError("No se pudo sumar el jugador al club.")
            return jugador
