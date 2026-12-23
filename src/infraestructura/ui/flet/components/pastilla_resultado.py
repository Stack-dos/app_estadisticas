"""Pastilla "Victoria" o "Derrota" (F15): la misma en el listado de partidos y en el detalle.

Fondo suave con texto del mismo tono. El resultado va escrito: nunca se distingue solo por el color.
"""

import flet as ft

from infraestructura.ui.flet.estilo import COLOR_EXITO_FONDO, COLOR_EXITO_TEXTO, ESPACIO_CHICO, RADIO

VICTORIA, DERROTA = "Victoria", "Derrota"


def crear_pastilla_resultado(gano: bool) -> ft.Container:
    """Arma la pastilla del resultado visto desde el club activo: verde si gano, roja si perdio."""
    return ft.Container(
        content=ft.Text(
            VICTORIA if gano else DERROTA,
            weight=ft.FontWeight.W_600,
            color=COLOR_EXITO_TEXTO if gano else ft.Colors.ON_ERROR_CONTAINER,
        ),
        bgcolor=COLOR_EXITO_FONDO if gano else ft.Colors.ERROR_CONTAINER,
        border_radius=RADIO,
        padding=ft.Padding.symmetric(horizontal=ESPACIO_CHICO, vertical=2),
    )
