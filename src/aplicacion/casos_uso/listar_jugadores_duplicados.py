from itertools import combinations

from aplicacion.casos_uso.listar_jugadores_todos import a_dto
from aplicacion.dtos.jugador_dto import ParDuplicadoDTO
from aplicacion.servicios.identificador_jugadores import clave_nombre, se_parecen
from dominio.entidades.jugador import JugadorConClub
from dominio.repositorios.jugador_repositorio import JugadorRepositorio
from utils import id_persistido


class ListarJugadoresDuplicadosUseCase:
    """Busca jugadores que podrian ser la misma persona (US-234). Solo sugiere: fusionarlos lo decide el usuario."""

    def __init__(self, repo: JugadorRepositorio):
        """
        Args:
            repo (JugadorRepositorio): Repositorio de jugadores.
        """
        self.repo = repo

    def ejecutar(self) -> list[ParDuplicadoDTO]:
        """
        Returns:
            list[ParDuplicadoDTO]: Por apellido, cada par que se llama igual (`clave_nombre`) o, si los dos estan hoy
                en el mismo club, que se parece (`se_parecen`). No estan los que jugaron un mismo partido: son dos
                personas.
        """
        # shortcut: compara todos contra todos, agrupar por club y por clave si hay miles de jugadores
        filas = [
            (fila, clave_nombre(fila.jugador.nombre, fila.jugador.apellido))
            for fila in self.repo.listar_con_club_actual()
        ]
        return [
            ParDuplicadoDTO(a_dto(uno), a_dto(otro))
            for (uno, clave), (otro, otra_clave) in combinations(filas, 2)
            if (clave == otra_clave or _parecidos_en_su_club(uno, otro)) and not self._jugaron_juntos(uno, otro)
        ]

    def _jugaron_juntos(self, uno: JugadorConClub, otro: JugadorConClub) -> bool:
        ids = (id_persistido(fila.jugador.idJugador, "Jugador") for fila in (uno, otro))
        return bool(self.repo.partidos_en_comun(*ids))


def _parecidos_en_su_club(uno: JugadorConClub, otro: JugadorConClub) -> bool:
    return uno.nombreClub is not None and uno.nombreClub == otro.nombreClub and se_parecen(uno.jugador, otro.jugador)
