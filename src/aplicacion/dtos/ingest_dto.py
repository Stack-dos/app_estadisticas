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


@dataclass(frozen=True)
class FilaPlanillaDTO:
    """Una fila de la planilla de partido: un jugador o la fila `TOTALES` de su equipo (US-201).

    `nombre` va como en el archivo (`APELLIDOS, NOMBRES`, o `TOTALES`). `minutos` va sin redondear
    (`13:29` -> 13.4833...): la US-215 compara la suma contra `TOTALES` con tolerancia.
    """

    nombre: str
    minutos: float
    puntos: int
    t2c: int
    t2l: int
    t3c: int
    t3l: int
    t1c: int
    t1l: int
    rebotesDef: int
    rebotesOf: int
    asistencias: int
    recuperos: int
    perdidas: int
    taponesRealizados: int
    taponesRecibidos: int
    faltasCometidas: int
    faltasRecibidas: int


@dataclass(frozen=True)
class EquipoPlanillaDTO:
    """El bloque de un equipo en la planilla de partido: su club, sus jugadores y su fila `TOTALES` (US-201)."""

    club: str
    jugadores: tuple[FilaPlanillaDTO, ...]
    totales: FilaPlanillaDTO


@dataclass(frozen=True)
class PlanillaPartidoDTO:
    """La planilla de partido de Gesdeportiva ya leida, venga del Excel o del PDF (US-201, US-214).

    Los datos del titulo
    (`Estadísticas - LOCAL vs VISITANTE - CATEGORIA - CIUDAD - COMPETENCIA - TEMPORADA - ORGANIZADOR - AÑO`)
    van tal cual el archivo los nombra. La planilla no trae la fecha del partido.
    """

    local: EquipoPlanillaDTO
    visitante: EquipoPlanillaDTO
    categoria: str
    ciudad: str
    competencia: str
    temporada: str
    organizador: str
    anio: str
