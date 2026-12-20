"""Tests del arranque de la GUI (F03): si algo falla antes de abrir la ventana, queda en el log y se avisa.

No se abre ninguna ventana: `ft.run` se reemplaza por una funcion que dibuja en una page falsa.
"""

import logging
import sqlite3
from unittest.mock import MagicMock

import flet as ft
import pytest
from ayudantes_flet import textos

import config.rutas as r
from infraestructura.ui.flet import app


class _BaseBloqueada:
    """Hace de SQLiteManager con la base tomada por otro proceso."""

    def __init__(self, *_args: object) -> None:
        self.cerrada = False

    def connect(self) -> sqlite3.Connection:
        raise sqlite3.OperationalError("database is locked")

    def close_connection(self) -> None:
        self.cerrada = True


@pytest.fixture
def ventanas(monkeypatch, tmp_path):
    """Lo que hubiera mostrado `ft.run`: los textos de cada ventana que se abrio."""
    monkeypatch.setattr(r, "DATOS_DIR", str(tmp_path))
    abiertas: list[list[str]] = []

    def run_falso(destino, **_kwargs) -> None:
        page = MagicMock(spec=ft.Page)
        page.window = MagicMock()
        destino(page)
        abiertas.append([t for control in page.add.call_args.args for t in textos(control)])

    monkeypatch.setattr(ft, "run", run_falso)
    return abiertas


def test_un_error_inesperado_al_arrancar_queda_en_el_log_con_traceback(monkeypatch, ventanas, caplog):
    monkeypatch.setattr(app, "SQLiteManager", _BaseBloqueada)

    with caplog.at_level(logging.ERROR):
        app.ejecutar()

    registro = next(rec for rec in caplog.records if rec.levelno == logging.ERROR)
    assert registro.exc_info is not None
    assert isinstance(registro.exc_info[1], sqlite3.OperationalError)


def test_un_error_inesperado_al_arrancar_muestra_la_ventana_de_error_con_la_ruta_real_del_log(monkeypatch, ventanas):
    monkeypatch.setattr(app, "SQLiteManager", _BaseBloqueada)

    app.ejecutar()

    assert len(ventanas) == 1  # solo la de error: la app no llego a abrirse
    titulo, detalle = ventanas[0]
    assert titulo == "No se pudo iniciar StatsPro"
    assert r.APP_LOG_FILE in detalle
