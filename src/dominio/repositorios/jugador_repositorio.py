from abc import ABC, abstractmethod

from dominio.entidades.club import Club
from dominio.entidades.jugador import Jugador, JugadorClub, JugadorConClub


class JugadorRepositorio(ABC):
    "Maneja Jugador y JugadorClub"

    @abstractmethod
    def buscar_por_id(self, id_jugador: int) -> Jugador | None:
        "Busca un jugador por id"
        pass

    @abstractmethod
    def buscar_por_club(self, idClub: int) -> list[Jugador] | None:
        "Busca los jugadores actuales de un club (vinculo vigente, sin fechaHasta)"
        pass

    @abstractmethod
    def listar_conocidos_del_club(self, id_club: int) -> list[Jugador]:
        """Jugadores que pasaron por el club (algun vinculo o alguna de sus listas de buena fe) y que hoy no estan
        en otro club. Es donde la US-211 busca a quien corresponde un nombre de un listado."""
        pass

    @abstractmethod
    def buscar_por_nombre(self, texto: str) -> list[Jugador]:
        "Busca jugadores por nombre o apellido en todos los clubes, sin distinguir mayusculas ni tildes"
        pass

    @abstractmethod
    def guardar(self, jugador: Jugador) -> Jugador | None:
        pass

    @abstractmethod
    def actualizar(self, jugador: Jugador) -> Jugador | None:
        "Actualiza nombre, apellido y anioNacimiento de un jugador existente"
        pass

    @abstractmethod
    def jugador_en_uso(self, id_jugador: int) -> bool:
        "Indica si el jugador tiene partidos cargados o figura en alguna lista de buena fe"
        pass

    @abstractmethod
    def eliminar(self, id_jugador: int) -> bool:
        "Elimina un jugador de la base de datos"
        pass

    @abstractmethod
    def link_to_club(self, jc: JugadorClub) -> JugadorClub | None:
        "Vincula un jugador con un club, verificando link con otro club"
        pass

    @abstractmethod
    def club_activo(self, id_jugador: int) -> Club | None:
        "Devuelve el club activo de un jugador"
        pass

    @abstractmethod
    def historial_vinculos(self, id_jugador: int) -> list[JugadorClub]:
        "Devuelve todos los vinculos de un jugador con clubes (vigentes y cerrados), del mas antiguo al mas reciente"
        pass

    @abstractmethod
    def cerrar_vinculo(self, id_jugador: int, fecha_hasta: str) -> JugadorClub | None:
        "Cierra el vinculo vigente de un jugador cargando su fechaHasta. None si no habia vinculo vigente"
        pass

    @abstractmethod
    def listar_con_club_actual(self) -> list[JugadorConClub]:
        "Todos los jugadores de la base con su club vigente (o None), ordenados por apellido y nombre"
        pass

    @abstractmethod
    def partidos_en_comun(self, id_jugador: int, id_otro: int) -> list[str]:
        "Los partidos que jugaron los dos, como texto para mostrar: '2026-05-10: Atenas vs Pesca' (US-234)"
        pass

    @abstractmethod
    def contar_a_mover(self, id_queda: int, id_absorbido: int) -> tuple[int, int]:
        "Cuantos partidos y cuantas listas de buena fe pasarian del absorbido al que queda (US-234)"
        pass

    @abstractmethod
    def fusionar(self, id_queda: int, id_absorbido: int, vinculos: list[JugadorClub]) -> None:
        """Pasa partidos y listas del absorbido al que queda, reemplaza los vinculos de los dos por `vinculos` y
        elimina al absorbido (US-234). No puede haber partidos en comun: se revisa antes."""
        pass
