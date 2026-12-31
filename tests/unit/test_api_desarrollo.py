"""`make web`: con que direccion y que datos se abre el front en desarrollo (US-237)."""

from types import SimpleNamespace

import pytest

from infraestructura.api import desarrollo


def test_el_token_va_en_la_parte_de_la_url_que_no_viaja():
    assert desarrollo.url_de_entrada("http://localhost:3000", "abc") == "http://localhost:3000/#t=abc"


def test_sin_node_explica_que_falta(monkeypatch):
    monkeypatch.setattr(desarrollo.shutil, "which", lambda _: None)

    with pytest.raises(SystemExit, match="instalá Node"):
        desarrollo.main()


def test_levanta_next_con_la_direccion_de_la_api(monkeypatch, tmp_path, capsys):
    class _Servidor:
        url = "http://127.0.0.1:5555"

        def __init__(self, _app):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

    llamadas = []
    (tmp_path / "node_modules").mkdir()
    monkeypatch.setattr(desarrollo, "CARPETA_WEB", tmp_path)
    monkeypatch.setattr(desarrollo, "ServidorLocal", _Servidor)
    monkeypatch.setattr(desarrollo, "contexto_de_escritorio", lambda: SimpleNamespace())
    monkeypatch.setattr(desarrollo, "generar_token", lambda: "tok")
    monkeypatch.setattr(desarrollo.shutil, "which", lambda _: "npm")
    monkeypatch.setattr(desarrollo.subprocess, "run", lambda comando, **opciones: llamadas.append((comando, opciones)))

    desarrollo.main()

    comando, opciones = llamadas[0]
    assert comando[:3] == ["npm", "run", "dev"]
    assert comando[comando.index("--hostname") + 1] == "localhost"  # solo esta PC
    assert opciones["env"]["STATSPRO_API_URL"] == "http://127.0.0.1:5555"
    assert "http://localhost:3000/#t=tok" in capsys.readouterr().out
