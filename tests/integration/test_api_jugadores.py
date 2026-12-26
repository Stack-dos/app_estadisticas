"""Jugadores y sus vinculos por HTTP (US-236): pedidos correctos y errores de dominio."""

import pytest


@pytest.fixture
def api(api_con_sesion):
    return api_con_sesion


@pytest.fixture
def club(api) -> int:
    return api.post("/api/clubes", json={"nombre": "Atenas"}).json()["idClub"]


@pytest.fixture
def jugador(api) -> int:
    datos = {"nombre": "Manu", "apellido": "Ginóbili", "anioNacimiento": 1977}
    return api.post("/api/jugadores", json=datos).json()["id"]


def test_editar_y_buscar_un_jugador_sin_importar_tildes(api, jugador):
    editado = api.put(f"/api/jugadores/{jugador}", json={"nombre": "Emanuel", "apellido": "Ginóbili"})

    assert editado.status_code == 200
    encontrados = api.get("/api/jugadores/busqueda", params={"texto": "ginobili"}).json()
    assert [(j["id"], j["nombre_completo"], j["anioNacimiento"]) for j in encontrados] == [
        (jugador, "Emanuel Ginóbili", None)
    ]


def test_registrar_un_jugador_sin_apellido_da_422(api):
    respuesta = api.post("/api/jugadores", json={"nombre": "Manu", "apellido": " "})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (422, "DatoInvalidoError")


def test_editar_un_jugador_que_no_existe_da_404(api):
    respuesta = api.put("/api/jugadores/99", json={"nombre": "A", "apellido": "B"})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (404, "JugadorNoEncontradoError")


def test_vincular_dar_de_baja_y_eliminar_un_jugador(api, club, jugador):
    alta = api.post(f"/api/jugadores/{jugador}/vinculo", json={"idClub": club, "fechaDesde": "2026-01-01"})
    assert alta.status_code == 201
    assert alta.json()["fechaHasta"] is None
    assert [j["id"] for j in api.get(f"/api/clubes/{club}/jugadores").json()] == [jugador]

    repetido = api.post(f"/api/jugadores/{jugador}/vinculo", json={"idClub": club, "fechaDesde": "2026-02-01"})
    assert (repetido.status_code, repetido.json()["codigo"]) == (409, "VinculoActivoExistenteError")

    baja = api.post(f"/api/jugadores/{jugador}/vinculo/cierre", json={"fechaHasta": "2026-06-30"})
    assert (baja.status_code, baja.json()["fechaHasta"]) == (200, "2026-06-30")
    assert api.get("/api/jugadores").json()[0]["club"] is None

    assert api.delete(f"/api/jugadores/{jugador}").status_code == 204
    assert api.get("/api/jugadores").json() == []
