"""Validacion de la planilla de partido contra su propia fila `TOTALES` (US-215).

`TOTALES` es el resultado final del partido. Si la suma de los jugadores no coincide, la planilla esta mal
exportada (p. ej. le falta un jugador) y la US-216 no la importa. Salvo que el usuario, avisado, acepte importarla
con `con_totales_recalculados` (US-207).
"""

from dataclasses import fields, replace
from typing import Any

# Diferencia vive con los DTOs porque la vista previa de la US-216 la devuelve; se reexporta aca.
from aplicacion.dtos.ingest_dto import Diferencia, EquipoPlanillaDTO, FilaPlanillaDTO, PlanillaPartidoDTO
from dominio.entidades.partido import CAMPOS_OPCIONALES_BOXSCORE

__all__ = ["COLUMNAS", "Diferencia", "con_totales_recalculados", "validar_totales"]

# Las columnas que se suman: el nombre, el dorsal o el `+/-` no tienen un total que comparar
_SIN_TOTAL = {"nombre", *CAMPOS_OPCIONALES_BOXSCORE}
COLUMNAS = tuple(campo.name for campo in fields(FilaPlanillaDTO) if campo.name not in _SIN_TOTAL)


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


def con_totales_recalculados(planilla: PlanillaPartidoDTO) -> PlanillaPartidoDTO:
    """
    La misma planilla con cada columna que no coincide reemplazada en `TOTALES` por la suma de los jugadores.

    Lo que coincide no se toca (los minutos dentro de la tolerancia siguen como venian). Si cambian los puntos,
    cambia el resultado del partido: la pantalla lo advierte antes de llamarla.
    """
    diferencias = validar_totales(planilla)

    def recalcular(equipo: EquipoPlanillaDTO) -> EquipoPlanillaDTO:
        # Any: `Diferencia.suma` es float para todas, pero la suma de una columna entera es un int
        sumas: dict[str, Any] = {d.columna: d.suma for d in diferencias if d.equipo == equipo.club}
        return replace(equipo, totales=replace(equipo.totales, **sumas)) if sumas else equipo

    return replace(planilla, local=recalcular(planilla.local), visitante=recalcular(planilla.visitante))


def _suma_y_total(equipo: EquipoPlanillaDTO, columna: str) -> tuple[float, float]:
    return sum(getattr(jugador, columna) for jugador in equipo.jugadores), getattr(equipo.totales, columna)


def _coinciden(columna: str, suma: float, total: float, cantidad_jugadores: int) -> bool:
    if columna != "minutos":
        return suma == total
    # shortcut: 1 segundo por jugador, por si Gesdeportiva corta las fracciones de cada fila (la unica planilla
    # real difiere en 5 s con 12 jugadores); ajustar si una planilla buena se pasa.
    return round(abs(suma - total) * 60) <= cantidad_jugadores
