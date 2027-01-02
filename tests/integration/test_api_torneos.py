"""Competencias, categorias, inscripciones y listas de buena fe por HTTP (US-236)."""

from types import SimpleNamespace

import pytest


@pytest.fixture
def api(api_con_sesion):
    return api_con_sesion


@pytest.fixture
def torneo(api) -> SimpleNamespace:
    """Un club con dos jugadores, inscripto en una competencia con la categoria U13."""
    club = api.post("/api/clubes", json={"nombre": "Atenas"}).json()["idClub"]
    categoria = api.post("/api/categorias", json={"nombre": "U13"}).json()["idCategoria"]
    competencia = api.post(
        "/api/competencias", json={"nombre": "Apertura", "anio": 2026, "idCategorias": [categoria]}
    ).json()["idCompetencia"]
    jugadores = []
    for nombre in ("Ana", "Bea"):
        id_jugador = api.post("/api/jugadores", json={"nombre": nombre, "apellido": "Paz"}).json()["id"]
        api.post(f"/api/jugadores/{id_jugador}/vinculo", json={"idClub": club, "fechaDesde": "2026-01-01"})
        jugadores.append(id_jugador)
    pedido = {"idClub": club, "idCategoria": categoria, "idCompetencia": competencia, "fechaPresentacion": "2026-03-01"}
    respuesta = api.post("/api/inscripciones", json=pedido)
    assert respuesta.status_code == 201
    return SimpleNamespace(
        club=club,
        categoria=categoria,
        competencia=competencia,
        jugadores=jugadores,
        pedido=pedido,
        inscripcion=respuesta.json()["idInscripcion"],
    )


def test_la_competencia_se_crea_con_sus_categorias(api, torneo):
    assert [c["nombre"] for c in api.get("/api/competencias").json()] == ["Apertura"]
    categorias = api.get(f"/api/competencias/{torneo.competencia}/categorias").json()
    assert categorias == api.get("/api/categorias").json() == [{"idCategoria": torneo.categoria, "nombre": "U13"}]


def test_habilitar_quitar_y_eliminar_una_categoria(api, torneo):
    otra = api.post("/api/categorias", json={"nombre": "U15"}).json()["idCategoria"]
    ruta = f"/api/competencias/{torneo.competencia}/categorias/{otra}"

    assert api.post(ruta).status_code == 201
    repetida = api.post(ruta)
    assert (repetida.status_code, repetida.json()["codigo"]) == (409, "CategoriaYaHabilitadaError")
    en_uso = api.delete(f"/api/categorias/{otra}")
    assert (en_uso.status_code, en_uso.json()["codigo"]) == (409, "CategoriaEnUsoError")

    assert api.delete(ruta).status_code == 204
    assert api.delete(f"/api/categorias/{otra}").status_code == 204


def test_no_se_borra_lo_que_esta_en_uso(api, torneo):
    competencia = api.delete(f"/api/competencias/{torneo.competencia}")
    categoria = api.delete(f"/api/competencias/{torneo.competencia}/categorias/{torneo.categoria}")

    assert (competencia.status_code, competencia.json()["codigo"]) == (409, "CompetenciaEnUsoError")
    assert (categoria.status_code, categoria.json()["codigo"]) == (409, "CategoriaConInscripcionesError")


def test_inscribir_dos_veces_da_409_y_en_una_competencia_inexistente_404(api, torneo):
    repetida = api.post("/api/inscripciones", json=torneo.pedido)
    inexistente = api.post("/api/inscripciones", json={**torneo.pedido, "idCompetencia": 99})

    assert (repetida.status_code, repetida.json()["codigo"]) == (409, "InscripcionDuplicadaError")
    assert (inexistente.status_code, inexistente.json()["codigo"]) == (404, "CompetenciaNoEncontradaError")
    assert len(api.get(f"/api/clubes/{torneo.club}/inscripciones").json()) == 1


def test_agregar_varios_a_la_lista_informa_los_rechazados(api, torneo):
    ruta = f"/api/inscripciones/{torneo.inscripcion}/jugadores"
    ana, bea = torneo.jugadores

    resultado = api.post(ruta, json={"idJugadores": [ana, bea, 99]}).json()

    assert resultado["agregados"] == [ana, bea]
    assert [r["idJugador"] for r in resultado["rechazados"]] == [99]
    assert {j["id"] for j in api.get(ruta).json()} == {ana, bea}


def test_quitar_un_jugador_vaciar_la_lista_y_dar_de_baja_la_inscripcion(api, torneo):
    ruta = f"/api/inscripciones/{torneo.inscripcion}/jugadores"
    ana, bea = torneo.jugadores
    api.post(ruta, json={"idJugadores": [ana, bea]})

    assert api.delete(f"{ruta}/{ana}").json()["idJugador"] == ana
    ya_no_esta = api.delete(f"{ruta}/{ana}")
    assert (ya_no_esta.status_code, ya_no_esta.json()["codigo"]) == (422, "JugadorNoEstaEnListaError")
    assert api.delete(ruta).json() == {"quitados": 1}

    assert api.delete(f"/api/inscripciones/{torneo.inscripcion}").status_code == 204
    assert api.get(ruta).status_code == 404
    assert api.delete(f"/api/competencias/{torneo.competencia}").status_code == 204


def _categoria(api, nombre: str) -> int:
    return api.post("/api/categorias", json={"nombre": nombre}).json()["idCategoria"]


def test_cambiar_las_categorias_de_una_vez(api, torneo):
    u15, u17 = _categoria(api, "U15"), _categoria(api, "U17")
    ruta = f"/api/competencias/{torneo.competencia}/categorias"

    respuesta = api.put(ruta, json={"idCategorias": [torneo.categoria, u15, u15]})

    assert respuesta.status_code == 200
    assert {c["idCategoria"] for c in respuesta.json()} == {torneo.categoria, u15}
    api.put(ruta, json={"idCategorias": [torneo.categoria, u17]})
    assert {c["idCategoria"] for c in api.get(ruta).json()} == {torneo.categoria, u17}
    inexistente = api.put("/api/competencias/99/categorias", json={"idCategorias": []})
    assert (inexistente.status_code, inexistente.json()["codigo"]) == (404, "CompetenciaNoEncontradaError")


def test_cambiar_las_categorias_es_todo_o_nada(api, torneo):
    u15 = _categoria(api, "U15")
    ruta = f"/api/competencias/{torneo.competencia}/categorias"

    # Habilita U15 primero y despues falla al quitar U13, que tiene un club inscripto
    respuesta = api.put(ruta, json={"idCategorias": [u15]})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (409, "CategoriaConInscripcionesError")
    assert [c["idCategoria"] for c in api.get(ruta).json()] == [torneo.categoria]


@pytest.mark.parametrize("fecha", ["", "1/3/2026"])
def test_inscribir_sin_una_fecha_valida_da_422(api, torneo, fecha):
    respuesta = api.post("/api/inscripciones", json={**torneo.pedido, "fechaPresentacion": fecha})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (422, "DatoInvalidoError")
