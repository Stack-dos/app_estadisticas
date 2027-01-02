from dataclasses import dataclass, field


@dataclass
class JugadorDTO:  # Sale en RegistrarJugadorUseCase.execute()
    nombre_completo: str
    id: int
    anioNacimiento: int | None
    nombre: str = field(default="", compare=False)
    apellido: str = field(default="", compare=False)


@dataclass
class CrearJugadorDTO:  # Entra en RegistrasJugadorUseCase.execute
    nombre: str
    apellido: str
    anioNacimiento: int | None = None


@dataclass
class EditarJugadorDTO:
    """Entra en EditarJugadorUseCase.ejecutar()."""

    idJugador: int
    nombre: str
    apellido: str
    anioNacimiento: int | None = None


@dataclass
class JugadorConClubDTO:
    """Sale de ListarJugadoresTodosUseCase: un jugador con su club vigente ("En todos los clubes")."""

    nombre_completo: str
    id: int
    anioNacimiento: int | None
    club: str | None


@dataclass
class ParDuplicadoDTO:
    """Sale de ListarJugadoresDuplicadosUseCase: dos jugadores que podrian ser el mismo (US-234)."""

    uno: JugadorConClubDTO
    otro: JugadorConClubDTO


@dataclass
class VistaPreviaFusionDTO:
    """Sale de FusionarJugadoresUseCase.vista_previa(): que pasaria al fusionar, sin hacerlo (US-234).

    `partidos`, `vinculos` y `listas` son los que pasan al que queda. Si `partidos_en_comun` trae alguno, no se
    puede fusionar. `club_que_deja` es el club actual del absorbido cuando el que queda esta en otro.
    """

    partidos: int
    vinculos: int
    listas: int
    partidos_en_comun: list[str]
    club_que_deja: str | None
