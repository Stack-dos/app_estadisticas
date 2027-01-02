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


NUEVO = {"nombre": "Manu", "apellido": "Ginóbili", "anioNacimiento": 1977, "fechaDesde": "2026-01-01"}


def test_crear_un_jugador_en_el_club(api, club):
    creado = api.post(f"/api/clubes/{club}/jugadores", json=NUEVO)

    assert (creado.status_code, creado.json()["nombre_completo"]) == (201, "Manu Ginóbili")
    assert [j["id"] for j in api.get(f"/api/clubes/{club}/jugadores").json()] == [creado.json()["id"]]


@pytest.mark.parametrize(
    "cambios, id_club, esperado",
    [
        pytest.param({"fechaDesde": ""}, None, (422, "DatoInvalidoError"), id="sin-fecha"),
        pytest.param({}, 99, (404, "ClubNoEncontradoError"), id="club-inexistente"),
        pytest.param({"apellido": ""}, None, (422, "DatoInvalidoError"), id="sin-apellido"),
    ],
)
def test_si_no_se_puede_sumar_al_club_el_jugador_tampoco_queda_creado(api, club, cambios, id_club, esperado):
    respuesta = api.post(f"/api/clubes/{id_club or club}/jugadores", json={**NUEVO, **cambios})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == esperado
    assert api.get("/api/jugadores").json() == []


def test_ver_los_duplicados_y_fusionarlos(api, club, jugador):
    otro = api.post("/api/jugadores", json={"nombre": "MANU", "apellido": "GINOBILI"}).json()["id"]
    api.post(f"/api/jugadores/{otro}/vinculo", json={"idClub": club, "fechaDesde": "2026-01-01"})

    [par] = api.get("/api/jugadores/duplicados").json()
    assert {par["uno"]["id"], par["otro"]["id"]} == {jugador, otro}

    previa = api.get(f"/api/jugadores/{jugador}/fusion", params={"idAbsorbido": otro})
    assert previa.json() == {
        "partidos": 0,
        "vinculos": 1,
        "listas": 0,
        "partidos_en_comun": [],
        "club_que_deja": None,
    }

    fusion = api.post(f"/api/jugadores/{jugador}/fusion", json={"idAbsorbido": otro})
    assert (fusion.status_code, fusion.json()["id"]) == (200, jugador)
    assert [(j["id"], j["club"]) for j in api.get("/api/jugadores").json()] == [(jugador, "Atenas")]
    assert api.get("/api/jugadores/duplicados").json() == []

    repetida = api.post(f"/api/jugadores/{jugador}/fusion", json={"idAbsorbido": otro})
    assert (repetida.status_code, repetida.json()["codigo"]) == (404, "JugadorNoEncontradoError")
