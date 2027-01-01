"""La app de escritorio sin abrir ventanas: que se abre, y que ve el usuario si algo falla (US-242)."""

from pathlib import Path

import pytest

import config.rutas as r
from infraestructura import escritorio
from infraestructura.api.servidor import ServidorNoArrancoError
from infraestructura.persistencia.migraciones import MigracionError


@pytest.fixture
def pantalla(monkeypatch, tmp_path):
    """Lo que se mostro: ("ventana", url), ("error", texto) o ("webview2", "")."""
    (tmp_path / "index.html").write_text("<p>StatsPro</p>", encoding="utf-8")
    monkeypatch.setattr(r, "FRONT_DIR", str(tmp_path))
    monkeypatch.setattr(r, "DB_FILE", str(tmp_path / "datos" / "x.db"))
    monkeypatch.setattr(r, "SESSION_FILE", str(tmp_path / "session.json"))
    vistas: list[tuple[str, str]] = []
    monkeypatch.setattr(escritorio, "hay_navegador", lambda: True)
    monkeypatch.setattr(escritorio, "abrir_ventana", lambda url: vistas.append(("ventana", url)))
    monkeypatch.setattr(escritorio, "mostrar_error", lambda texto: vistas.append(("error", texto)))
    monkeypatch.setattr(escritorio, "ofrecer_webview2", lambda: vistas.append(("webview2", "")))
    return vistas


def test_abre_la_ventana_con_el_token_y_crea_la_base(pantalla):
    escritorio.ejecutar()

    [(que, url)] = pantalla
    assert que == "ventana"
    assert url.startswith("http://127.0.0.1:") and "/#t=" in url
    assert Path(r.DB_FILE).is_file()


def test_sin_webview2_lo_ofrece_y_no_abre_nada(pantalla, monkeypatch):
    monkeypatch.setattr(escritorio, "hay_navegador", lambda: False)
    escritorio.ejecutar()
    assert pantalla == [("webview2", "")]


def test_sin_compilar_el_front_dice_como_hacerlo(pantalla):
    Path(r.FRONT_DIR, "index.html").unlink()
    escritorio.ejecutar()
    assert pantalla[0][0] == "error" and "npm run build" in pantalla[0][1]


def test_una_base_que_no_se_puede_abrir_muestra_donde_esta_el_log(pantalla, monkeypatch, tmp_path):
    (tmp_path / "rota.db").write_bytes(b"esto no es una base" * 100)
    monkeypatch.setattr(r, "DB_FILE", str(tmp_path / "rota.db"))
    escritorio.ejecutar()
    assert pantalla[0][0] == "error" and r.APP_LOG_FILE in pantalla[0][1]


def test_una_migracion_fallida_dice_donde_esta_la_copia():
    error = ServidorNoArrancoError("x")
    error.__cause__ = MigracionError("migracion rota", copia=Path("copia.db"))
    assert "migracion rota" in escritorio.explicar(error) and "copia.db" in escritorio.explicar(error)
