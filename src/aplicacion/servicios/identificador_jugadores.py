"""Reconoce a los jugadores de un listado por su nombre, dentro de un club (US-211).

Los archivos de la CAB no traen DNI ni fecha de nacimiento: solo `APELLIDOS, NOMBRES`. Para cada nombre se decide
si es un jugador que el club ya tiene, uno nuevo o un caso que tiene que resolver el usuario. No guarda nada: lo
usan la vista previa de la US-212 y la planilla de partido de la US-216, y el alta la hace el caso de uso al
confirmar.
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

from dominio.entidades.jugador import Jugador
from dominio.exceptions import DatoInvalidoError
from dominio.repositorios.jugador_repositorio import JugadorRepositorio
from utils import normalizar_texto


@dataclass(frozen=True)
class Existente:
    """El nombre es de un jugador que el club ya conoce."""

    jugador: Jugador


@dataclass(frozen=True)
class Nuevo:
    """Ningun jugador del club se llama asi: hay que darlo de alta con este nombre y apellido."""

    nombre: str
    apellido: str


@dataclass(frozen=True)
class Ambiguo:
    """Mas de un jugador del club se llama asi: el usuario elige cual es (o si es otro)."""

    nombre: str
    apellido: str
    candidatos: tuple[Jugador, ...]


Identificacion = Existente | Nuevo | Ambiguo


def separar_nombre(nombre_completo: str) -> tuple[str, str]:
    """
    Separa un nombre de la CAB en nombre y apellido.

    Args:
        nombre_completo (str): `APELLIDOS, NOMBRES`, p. ej. `DE LA FUENTE, JUAN CRUZ`.

    Returns:
        tuple[str, str]: `(nombre, apellido)` sin espacios de mas, p. ej. `("JUAN CRUZ", "DE LA FUENTE")`.

    Raises:
        DatoInvalidoError: Si no tiene la coma o le falta el apellido o el nombre.
    """
    apellido, coma, nombre = nombre_completo.partition(",")
    nombre, apellido = " ".join(nombre.split()), " ".join(apellido.split())
    if not coma or not nombre or not apellido:
        raise DatoInvalidoError(f"'{nombre_completo}' no tiene el formato 'APELLIDOS, NOMBRES'.")
    return nombre, apellido


def _clave(nombre: str, apellido: str) -> str:
    """Clave para comparar nombres sin tildes, mayusculas ni espacios de mas."""
    return f"{' '.join(normalizar_texto(apellido).split())}|{' '.join(normalizar_texto(nombre).split())}"


class IdentificadorJugadores:
    """Decide, para cada nombre de un listado, si es `Existente`, `Nuevo` o `Ambiguo` dentro de un club."""

    def __init__(self, repo_jugador: JugadorRepositorio):
        self.repo_jugador = repo_jugador

    def identificar(self, nombres: Iterable[str], id_club: int) -> list[Identificacion]:
        """
        Identifica cada nombre buscando solo entre los jugadores que el club conoce.

        Nunca empareja con jugadores de otro club: dos chicos que se llaman igual en clubes distintos son dos
        personas, asi que el mismo nombre en otro club da `Nuevo`.

        Args:
            nombres (Iterable[str]): Nombres `APELLIDOS, NOMBRES`, como los da `ListadoJugadoresDTO.nombres`.
            id_club (int): Club al que pertenece el listado.

        Returns:
            list[Identificacion]: Uno por nombre, en el mismo orden.

        Raises:
            DatoInvalidoError: Si algun nombre no tiene el formato `APELLIDOS, NOMBRES`.
        """
        por_clave: dict[str, list[Jugador]] = defaultdict(list)
        for jugador in self.repo_jugador.listar_conocidos_del_club(id_club):
            por_clave[_clave(jugador.nombre, jugador.apellido)].append(jugador)

        resultado: list[Identificacion] = []
        for nombre_completo in nombres:
            nombre, apellido = separar_nombre(nombre_completo)
            candidatos = por_clave.get(_clave(nombre, apellido), [])
            if not candidatos:
                resultado.append(Nuevo(nombre, apellido))
            elif len(candidatos) == 1:
                resultado.append(Existente(candidatos[0]))
            else:
                resultado.append(Ambiguo(nombre, apellido, tuple(candidatos)))
        return resultado
