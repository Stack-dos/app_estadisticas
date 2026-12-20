"""Validacion de la planilla de partido contra su propia fila `TOTALES` (US-215).

`TOTALES` es el resultado final del partido. Si la suma de los jugadores no coincide, la planilla esta mal
exportada (p. ej. le falta un jugador) y la US-216 no la importa.
"""

from dataclasses import dataclass, fields

from aplicacion.dtos.ingest_dto import EquipoPlanillaDTO, FilaPlanillaDTO, PlanillaPartidoDTO

COLUMNAS = tuple(campo.name for campo in fields(FilaPlanillaDTO) if campo.name != "nombre")


@dataclass(frozen=True)
class Diferencia:
    """Una columna de un equipo donde la suma de los jugadores no da lo que dice `TOTALES`.

    `columna` es el nombre del campo en `FilaPlanillaDTO`, p. ej. `puntos` o `t2c`.
    """

    equipo: str
    columna: str
    suma: float
    total: float


def validar_totales(planilla: PlanillaPartidoDTO) -> list[Diferencia]:
    """
    Compara, columna por columna, la suma de los jugadores de cada equipo con su fila `TOTALES`.

    Returns:
        list[Diferencia]: Las diferencias del local y despues las del visitante. Vacia si todo coincide.
    """
    return [
        Diferencia(equipo=equipo.club, columna=columna, suma=suma, total=total)
        for equipo in (planilla.local, planilla.visitante)
        for columna in COLUMNAS
        for suma, total in [_suma_y_total(equipo, columna)]
        if not _coinciden(columna, suma, total, len(equipo.jugadores))
    ]


def _suma_y_total(equipo: EquipoPlanillaDTO, columna: str) -> tuple[float, float]:
    return sum(getattr(jugador, columna) for jugador in equipo.jugadores), getattr(equipo.totales, columna)


def _coinciden(columna: str, suma: float, total: float, cantidad_jugadores: int) -> bool:
    if columna != "minutos":
        return suma == total
    # shortcut: 1 segundo por jugador, por si Gesdeportiva corta las fracciones de cada fila (la unica planilla
    # real difiere en 5 s con 12 jugadores); ajustar si una planilla buena se pasa.
    return round(abs(suma - total) * 60) <= cantidad_jugadores
