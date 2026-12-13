from dataclasses import dataclass


@dataclass(frozen=True)
class ListadoJugadoresDTO:
    """El listado "Jugadores" de Gesdeportiva ya leido, venga del Excel o del PDF (US-206, US-210).

    Los primeros siete campos salen del titulo
    (`Jugadores - CLUB - CATEGORIA - CIUDAD - COMPETENCIA - TEMPORADA - ORGANIZADOR - AÑO`), tal cual el archivo
    los nombra: `categoria` y `competencia` no coinciden con los nombres de la app, solo sirven de sugerencia.
    `nombres` va en el orden del archivo, en formato `APELLIDOS, NOMBRES` y sin espacios de mas.
    """

    club: str
    categoria: str
    ciudad: str
    competencia: str
    temporada: str
    organizador: str
    anio: str
    nombres: tuple[str, ...]
