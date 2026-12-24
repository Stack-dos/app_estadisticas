"""Barra superior compartida por todas las pantallas internas (US-106; repaso visual de la US-111).

Muestra el club activo y "Cerrar sesión". Es el unico lugar que dice cual es el club activo: las pantallas no lo
repiten en el subtitulo (F17). Si el usuario tiene mas de un club, el nombre es un menu para cambiarlo sin pasar
por "Mis clubes". La navegacion entre secciones (Inicio, Clubes...) paso al
menu lateral en la US-111 (`components/menu_lateral.py`), que tambien lleva el logo. Se arma de nuevo
con cada pantalla (el router reconstruye la `View` en cada cambio de ruta), asi que siempre refleja el
club actual sin tener que "avisarle" nada.
"""

from collections.abc import Callable, Sequence

import flet as ft

from aplicacion.dtos.club_dto import ClubDTO
from aplicacion.servicios.session_manager import SessionManager
from infraestructura.ui.flet.estilo import NOMBRE_APP

SIN_CLUB = "Sin club elegido"
SELECTOR_CLUB = "selector_club_activo"


def crear_barra_superior(
    page: ft.Page,
    sesion: SessionManager,
    clubes: Sequence[ClubDTO] = (),
    al_elegir_club: Callable[[int], None] | None = None,
) -> ft.AppBar:
    """
    Arma la barra: "StatsPro · <club activo>" a la izquierda y "Cerrar sesión" a la derecha.

    Args:
        page (ft.Page): La ventana, para navegar.
        sesion (SessionManager): De donde sale el club activo; se cierra con "Cerrar sesión".
        clubes (Sequence[ClubDTO]): Los clubes del usuario. Con mas de uno, el club activo es un menu.
        al_elegir_club (Callable[[int], None] | None): Recibe el id del club elegido en el menu.

    Returns:
        ft.AppBar: La barra, para el `appbar` de la `View`.
    """
    club = sesion.club_activo()

    def cerrar_sesion() -> None:
        """Handler de "Cerrar sesión". El orden importa: con la sesion abierta, el router devolveria a "/inicio"."""
        sesion.cerrar_sesion()
        page.navigate("/login")

    nombre = club.nombre if club is not None else SIN_CLUB
    titulo: ft.Control = ft.Text(f"{NOMBRE_APP} · {nombre}")
    if len(clubes) > 1 and al_elegir_club is not None:
        titulo = ft.Row(
            [
                ft.Text(f"{NOMBRE_APP} · "),
                ft.PopupMenuButton(
                    key=SELECTOR_CLUB,
                    content=ft.Row([ft.Text(nombre), ft.Icon(ft.Icons.ARROW_DROP_DOWN)], spacing=0, tight=True),
                    tooltip="Cambiar de club",
                    items=[_opcion_club(c, club, al_elegir_club) for c in clubes],
                ),
            ],
            spacing=0,
            tight=True,
        )

    return ft.AppBar(
        title=titulo,
        actions=[ft.TextButton("Cerrar sesión", on_click=cerrar_sesion)],
    )


def _opcion_club(club: ClubDTO, activo: ClubDTO | None, al_elegir: Callable[[int], None]) -> ft.PopupMenuItem:
    # Funcion aparte para que cada opcion capture su propio `club` y no el ultimo del bucle
    return ft.PopupMenuItem(
        content=club.nombre,
        checked=activo is not None and club.idClub == activo.idClub,
        on_click=lambda: al_elegir(club.idClub),
    )
