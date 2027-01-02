"""Reconoce a los jugadores de un listado por su nombre, dentro de un club (US-211).

Los archivos de la CAB no traen DNI ni fecha de nacimiento: solo `APELLIDOS, NOMBRES`. Para cada nombre se decide
si es un jugador que el club ya tiene, uno nuevo o un caso que tiene que resolver el usuario. No guarda nada: lo
usan la vista previa de la US-212 y la planilla de partido de la US-216, y el alta la hace el caso de uso al
confirmar.
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from difflib import SequenceMatcher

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


# Gesdeportiva escribe los guiones de sus PDF con el guion blando (U+00AD): se ve como "-" pero es otro caracter
_GUION_BLANDO = "\xad"


def clave_texto(texto: str) -> str:
    """
    Forma comun de un texto para compararlo: sin tildes ni mayusculas, espacios colapsados y el guion blando como "-".

    Args:
        texto (str): Un nombre, un apellido o el nombre de un club, como vino.

    Returns:
        str: La clave, p. ej. `"  GARCÍA\xadLÓPEZ "` -> `"garcia-lopez"`.
    """
    return " ".join(normalizar_texto(texto.replace(_GUION_BLANDO, "-")).split())


def clave_nombre(nombre: str, apellido: str) -> str:
    """
    La unica regla de "es el mismo nombre" de la app: dos jugadores con la misma clave se llaman igual.
    Para sugerir, sin decidir, esta `se_parecen`.

    La usan la identificacion de listados (US-211), la importacion de listas (US-212) y la carga de partido.

    Args:
        nombre (str): Nombres.
        apellido (str): Apellidos.

    Returns:
        str: `apellido|nombre`, cada parte pasada por `clave_texto`.
    """
    return f"{clave_texto(apellido)}|{clave_texto(nombre)}"


def _palabras(texto: str) -> list[str]:
    return clave_texto(texto).replace("-", " ").split()


def _casi_igual(una: str, otra: str) -> bool:
    """La misma palabra, o con una letra cambiada. Las cortas van exactas: `Luis` y `Luz` son otros nombres."""
    return una == otra or (min(len(una), len(otra)) >= 5 and SequenceMatcher(None, una, otra).ratio() >= 0.8)


def _mismo_nombre_de_pila(uno: str, otro: str) -> bool:
    """Casi igual, o uno es el comienzo del otro: `Rami` y `Ramiro`."""
    return _casi_igual(uno, otro) or (min(len(uno), len(otro)) >= 3 and (uno.startswith(otro) or otro.startswith(uno)))


def se_parecen(uno: Jugador, otro: Jugador) -> bool:
    """
    Dice si dos nombres podrian ser de la misma persona, uno corto y el otro completo o con un error de tipeo.

    Es para sugerir: dos hermanos tambien se pueden parecer. Solo tiene sentido dentro de un mismo club.

    Args:
        uno (Jugador): Un jugador.
        otro (Jugador): El otro.

    Returns:
        bool: True si todas las palabras del apellido mas corto estan en el otro, y coincide algun nombre de pila.
            P. ej. `Rami Sauce` y `RAMIRO SAUCE`, o `Dante Algarobo` y `DANTE LUIS ALGARROBO`.
    """
    corto, largo = sorted((_palabras(uno.apellido), _palabras(otro.apellido)), key=len)
    return (
        bool(corto)
        and all(any(_casi_igual(a, b) for b in largo) for a in corto)
        and any(_mismo_nombre_de_pila(a, b) for a in _palabras(uno.nombre) for b in _palabras(otro.nombre))
    )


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
        return self.identificar_personas((separar_nombre(n) for n in nombres), id_club)

    def identificar_personas(self, personas: Iterable[tuple[str, str]], id_club: int) -> list[Identificacion]:
        """
        Igual que `identificar`, con el nombre y el apellido ya separados (como los trae la carga de partido).

        Args:
            personas (Iterable[tuple[str, str]]): Pares `(nombre, apellido)`.
            id_club (int): Club en el que se busca.

        Returns:
            list[Identificacion]: Uno por persona, en el mismo orden.
        """
        por_clave: dict[str, list[Jugador]] = defaultdict(list)
        for jugador in self.repo_jugador.listar_conocidos_del_club(id_club):
            por_clave[clave_nombre(jugador.nombre, jugador.apellido)].append(jugador)

        resultado: list[Identificacion] = []
        for nombre, apellido in personas:
            candidatos = por_clave.get(clave_nombre(nombre, apellido), [])
            if not candidatos:
                resultado.append(Nuevo(nombre, apellido))
            elif len(candidatos) == 1:
                resultado.append(Existente(candidatos[0]))
            else:
                resultado.append(Ambiguo(nombre, apellido, tuple(candidatos)))
        return resultado
