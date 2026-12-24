"""Tests del dialogo de confirmacion (US-107, F15)."""

import ast
from pathlib import Path
from unittest.mock import MagicMock

import flet as ft
import pytest

from infraestructura.ui.flet.components.confirmacion import pedir_confirmacion

PANTALLAS = Path(__file__).parents[2] / "src" / "infraestructura" / "ui" / "flet" / "screens"


@pytest.mark.parametrize(
    ("peligroso", "fondo", "texto"), [(True, ft.Colors.ERROR, ft.Colors.ON_ERROR), (False, None, None)]
)
def test_solo_una_accion_peligrosa_pinta_el_boton_con_el_color_de_error(peligroso, fondo, texto):
    page = MagicMock(spec=ft.Page)

    pedir_confirmacion(page, "Titulo", "Mensaje", lambda: None, peligroso=peligroso)

    cancelar, confirmar = page.show_dialog.call_args.args[0].actions
    assert (confirmar.bgcolor, confirmar.color) == (fondo, texto)
    assert isinstance(cancelar, ft.TextButton)


def test_todas_las_confirmaciones_de_las_pantallas_son_peligrosas():
    """Hoy todas borran datos. Si una nueva no borra, este test hace pensarlo en vez de olvidarlo."""
    llamadas = [
        (archivo.name, nodo)
        for archivo in PANTALLAS.glob("*.py")
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8")))
        if isinstance(nodo, ast.Call) and getattr(nodo.func, "id", None) == "pedir_confirmacion"
    ]

    assert llamadas
    sin_marcar = [
        f"{archivo}:{nodo.lineno}" for archivo, nodo in llamadas if "peligroso" not in {k.arg for k in nodo.keywords}
    ]
    assert sin_marcar == []


def test_los_botones_que_borran_usan_el_estilo_de_peligro():
    textos = {"Eliminar", "Eliminar partido", "Quitar", "Vaciar lista", "Dar de baja inscripción"}
    encontrados, sin_estilo = set(), []
    for archivo in PANTALLAS.glob("*.py"):
        for nodo in ast.walk(ast.parse(archivo.read_text(encoding="utf-8"))):
            if not (isinstance(nodo, ast.Call) and getattr(nodo.func, "attr", None) in {"TextButton", "IconButton"}):
                continue
            nombrados = {k.arg: k.value for k in nodo.keywords}
            for valor in [*nodo.args, nombrados.get("tooltip")]:
                if isinstance(valor, ast.Constant) and valor.value in textos:
                    encontrados.add(valor.value)
                    if getattr(nombrados.get("style"), "id", None) != "ESTILO_PELIGRO":
                        sin_estilo.append(f"{archivo.name}:{nodo.lineno}")

    assert encontrados == textos
    assert sin_estilo == []
