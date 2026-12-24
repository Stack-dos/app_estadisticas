"""Deteccion de dos archivos del mismo partido dentro de una tanda (US-207).

En una tanda nada esta guardado todavia, asi que el "ya cargado" de la US-216 no los ve: el Excel y el PDF de un
mismo partido pasarian los dos. Se comparan por lo que no cambia entre formatos: el titulo y las filas `TOTALES`.
"""

from aplicacion.dtos.ingest_dto import PlanillaPartidoDTO


def misma_planilla(a: PlanillaPartidoDTO, b: PlanillaPartidoDTO) -> bool:
    """
    Indica si dos planillas describen el mismo partido: mismo titulo y mismas filas `TOTALES` de los dos equipos.

    Los jugadores no se comparan: alcanza con los totales, y asi no importa si un lector ordena distinto las filas.
    """
    return _clave(a) == _clave(b)


def _clave(p: PlanillaPartidoDTO) -> tuple[object, ...]:
    return (
        p.local.club,
        p.visitante.club,
        p.categoria,
        p.ciudad,
        p.competencia,
        p.temporada,
        p.organizador,
        p.anio,
        p.local.totales,
        p.visitante.totales,
    )
