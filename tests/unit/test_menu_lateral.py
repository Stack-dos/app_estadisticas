"""Tests del aspecto del menu lateral (F17). La navegacion esta en test_componentes_base.py."""

from unittest.mock import MagicMock

import flet as ft

from infraestructura.ui.flet.components.menu_lateral import crear_menu_lateral
from infraestructura.ui.flet.estilo import FUENTE, TAMANIO_MENU


def test_las_etiquetas_del_menu_tienen_al_menos_14_px_y_color_propio():
    """Sin color, el estilo pisa al de Material y en modo claro las etiquetas no se ven (F17)."""
    menu = crear_menu_lateral(MagicMock(spec=ft.Page), "/inicio")

    assert TAMANIO_MENU >= 14
    for estilo in (menu.unselected_label_text_style, menu.selected_label_text_style):
        assert (estilo.size, estilo.font_family) == (TAMANIO_MENU, FUENTE)
        assert estilo.color is not None
