"""El front y la API en la misma direccion: que pide token y que no (US-242)."""

import pytest
from fastapi.testclient import TestClient

from infraestructura.api.app import crear_api
from infraestructura.api.front import agregar_front


@pytest.fixture
def cliente(api, tmp_path):
    (tmp_path / "index.html").write_text("portada", encoding="utf-8")
    (tmp_path / "clubes").mkdir()
    (tmp_path / "clubes" / "index.html").write_text("clubes", encoding="utf-8")
    (tmp_path / "app.js").write_text("1", encoding="utf-8")
    with TestClient(agregar_front(crear_api(api.app.state.contexto, "tok"), tmp_path)) as cliente:
        yield cliente


def test_los_archivos_no_piden_token(cliente):
    assert cliente.get("/").text == "portada"
    assert cliente.get("/clubes/").text == "clubes"
    assert cliente.get("/app.js").headers["content-type"].startswith("text/javascript")
    assert cliente.get("/no-existe").status_code == 404


def test_la_api_lo_sigue_pidiendo(cliente):
    assert cliente.get("/api/version").status_code == 401
    assert cliente.get("/api/version", headers={"Authorization": "Bearer tok"}).status_code == 200


@pytest.mark.parametrize("ruta", ["/../secreto.txt", "/%2e%2e/secreto.txt", "/..%5csecreto.txt"])
def test_no_se_puede_salir_de_la_carpeta(cliente, tmp_path, ruta):
    (tmp_path.parent / "secreto.txt").write_text("secreto", encoding="utf-8")
    assert cliente.get(ruta).status_code == 404
