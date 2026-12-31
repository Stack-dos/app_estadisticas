"""Clubes por HTTP (US-236): pedidos correctos y errores de dominio."""

import pytest


@pytest.fixture
def api(api_con_sesion):
    return api_con_sesion


@pytest.fixture
def club(api) -> int:
    return api.post("/api/clubes", json={"nombre": "Atenas"}).json()["idClub"]


def test_crear_un_club_lo_deja_como_propio_y_no_como_rival(api, club):
    atenas = {"idClub": club, "nombre": "Atenas"}

    assert api.get("/api/clubes").json() == [atenas]
    assert api.get("/api/clubes/propios").json() == [atenas]
    assert api.get("/api/clubes/rivales").json() == []


def test_crear_un_club_repetido_da_409_con_el_mensaje_de_la_gui(api, club):
    respuesta = api.post("/api/clubes", json={"nombre": "atenas"})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (409, "ClubYaExisteError")
    assert respuesta.json()["mensaje"] == "Ya existe un club llamado 'atenas'"


def test_un_club_propio_no_se_renombra_ni_se_elimina(api, club):
    renombrar = api.put(f"/api/clubes/{club}", json={"nombre": "Otro"})
    eliminar = api.delete(f"/api/clubes/{club}")

    assert (renombrar.status_code, renombrar.json()["codigo"]) == (409, "ClubEnUsoError")
    assert (eliminar.status_code, eliminar.json()["codigo"]) == (409, "ClubEnUsoError")


def test_renombrar_y_eliminar_un_club_rival(api, crear_rival):
    rival = crear_rival("Pezca")

    assert api.put(f"/api/clubes/{rival}", json={"nombre": "Pesca"}).json() == {"idClub": rival, "nombre": "Pesca"}
    assert api.delete(f"/api/clubes/{rival}").status_code == 204
    assert api.get("/api/clubes/rivales").json() == []


def test_eliminar_un_club_que_no_existe_da_404(api):
    respuesta = api.delete("/api/clubes/99")

    assert respuesta.status_code == 404
    assert respuesta.json()["mensaje"] == "No existe ese club."
