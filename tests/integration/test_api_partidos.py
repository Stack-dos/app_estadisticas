"""Partidos por HTTP: carga, detalle, edicion y baja (US-236)."""

import copy

import pytest


@pytest.fixture
def api(api_con_sesion):
    return api_con_sesion


@pytest.fixture
def pedido(api) -> dict:
    """Un partido valido: Atenas (con un jugador que hizo 10) le gana 10 a 8 a un rival que todavia no existe."""
    club = api.post("/api/clubes", json={"nombre": "Atenas"}).json()["idClub"]
    categoria = api.post("/api/categorias", json={"nombre": "U13"}).json()["idCategoria"]
    competencia = api.post(
        "/api/competencias", json={"nombre": "Apertura", "anio": 2026, "idCategorias": [categoria]}
    ).json()["idCompetencia"]
    jugador = api.post("/api/jugadores", json={"nombre": "Ana", "apellido": "Paz"}).json()["id"]
    api.post(f"/api/jugadores/{jugador}/vinculo", json={"idClub": club, "fechaDesde": "2026-01-01"})
    destino = {"idCategoria": categoria, "idCompetencia": competencia}
    inscripcion = api.post(
        "/api/inscripciones", json={"idClub": club, "fechaPresentacion": "2026-03-01", **destino}
    ).json()["idInscripcion"]
    api.post(f"/api/inscripciones/{inscripcion}/jugadores", json={"idJugadores": [jugador]})
    return {
        "partido": {"fecha": "2026-05-10", "idClubLocal": club, "idClubVisitante": 0, **destino},
        "boxscore_propio": {
            "idClub": club,
            "estadisticas": [{"idJugador": jugador, "minutosJugados": 20, "puntos": 10, "t2c": 5, "t2l": 8}],
        },
        "rival_totales": {"idClub": 0, "puntos": 8},
        "nombre_rival_nuevo": "Pesca",
    }


@pytest.fixture
def partido(api, pedido) -> dict:
    respuesta = api.post("/api/partidos", json=pedido)
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def test_cargar_un_partido_crea_al_rival_y_se_ve_en_todas_las_consultas(api, partido):
    id_partido, club = partido["idPartido"], partido["idClubLocal"]

    assert [c["nombre"] for c in api.get("/api/clubes/rivales").json()] == ["Pesca"]
    resumen = api.get("/api/partidos").json()
    assert [(p["clubLocal"], p["puntosLocal"], p["clubVisitante"], p["puntosVisitante"]) for p in resumen] == [
        ("Atenas", 10, "Pesca", 8)
    ]
    assert api.get("/api/partidos", params={"idClub": club}).json() == resumen
    assert api.get("/api/partidos", params={"idClub": 99}).json() == []
    assert api.get(f"/api/partidos/{id_partido}").json()["fecha"] == "2026-05-10"
    assert [f["puntos"] for f in api.get(f"/api/partidos/{id_partido}/boxscore").json()] == [10]
    totales = api.get(f"/api/partidos/{id_partido}/totales").json()
    assert {t["nombreClub"]: t["origen"] for t in totales} == {"Atenas": "boxscore", "Pesca": "totales"}
    (lider,) = api.get(f"/api/clubes/{club}/lideres").json()
    assert (lider["puntos"], lider["partidosJugados"]) == (10, 1)
    (fila,) = api.get(f"/api/jugadores/{lider['idJugador']}/boxscore").json()
    assert (fila["idPartido"], fila["puntos"], fila["nombreClub"]) == (id_partido, 10, "Atenas")


def test_un_empate_da_422_y_no_deja_creado_al_rival(api, pedido):
    pedido["rival_totales"]["puntos"] = 10

    respuesta = api.post("/api/partidos", json=pedido)

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (422, "DatoInvalidoError")
    assert "no hay empates" in respuesta.json()["mensaje"]
    assert api.get("/api/clubes/rivales").json() == []


@pytest.mark.parametrize("cambio", [{"rival_totales": None}, {"rival_boxscore": {"idClub": 0}}])
def test_el_rival_viene_de_una_sola_forma(api, pedido, cambio):
    respuesta = api.post("/api/partidos", json={**pedido, **cambio})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (422, "DatoInvalidoError")
    assert api.get("/api/partidos").json() == []


def test_cargar_al_rival_con_su_planilla(api, pedido):
    fila = {"idJugador": None, "nombre": "Bea", "apellido": "Rey", "minutosJugados": 20, "puntos": 6}
    pedido["rival_boxscore"] = {"idClub": 0, "estadisticas": [{**fila, "t2c": 3, "t2l": 3}]}
    del pedido["rival_totales"]

    id_partido = api.post("/api/partidos", json=pedido).json()["idPartido"]

    boxscore = api.get(f"/api/partidos/{id_partido}/boxscore").json()
    assert {f["nombreClub"]: f["puntos"] for f in boxscore} == {"Atenas": 10, "Pesca": 6}


def test_editar_reemplaza_el_partido_de_la_ruta(api, pedido, partido):
    editado = copy.deepcopy(pedido)
    rival = partido["idClubVisitante"]
    editado["partido"] |= {"idClubVisitante": rival, "fecha": "2026-05-11", "idPartido": 99}
    editado["rival_totales"] = {"idClub": rival, "puntos": 4}
    editado["nombre_rival_nuevo"] = None

    respuesta = api.put(f"/api/partidos/{partido['idPartido']}", json=editado)

    assert respuesta.status_code == 200, respuesta.text
    assert [(p["idPartido"], p["fecha"], p["puntosVisitante"]) for p in api.get("/api/partidos").json()] == [
        (partido["idPartido"], "2026-05-11", 4)
    ]


def test_cargar_a_mano_dos_partidos_contra_el_mismo_rival_el_mismo_dia(api, pedido, partido):
    """US-114: la pantalla avisa, pero se puede guardar igual."""
    pedido["partido"]["idClubVisitante"] = pedido["rival_totales"]["idClub"] = partido["idClubVisitante"]
    pedido["nombre_rival_nuevo"] = None

    respuesta = api.post("/api/partidos", json=pedido)

    assert respuesta.status_code == 201, respuesta.text
    assert len(api.get("/api/partidos").json()) == 2


def test_cargar_ignora_el_id_del_cuerpo_y_no_pisa_otro_partido(api, pedido, partido):
    otro = copy.deepcopy(pedido)
    rival = partido["idClubVisitante"]
    otro["partido"] |= {"idClubVisitante": rival, "fecha": "2026-06-01", "idPartido": partido["idPartido"]}
    otro["rival_totales"]["idClub"] = rival
    otro["nombre_rival_nuevo"] = None

    assert api.post("/api/partidos", json=otro).status_code == 201
    assert len(api.get("/api/partidos").json()) == 2


def test_eliminar_un_partido_y_despues_ya_no_existe(api, pedido, partido):
    ruta = f"/api/partidos/{partido['idPartido']}"

    assert api.delete(ruta).status_code == 204
    for respuesta in (api.get(ruta), api.delete(ruta), api.put(ruta, json=pedido)):
        assert (respuesta.status_code, respuesta.json()["mensaje"]) == (404, "No existe ese partido.")


def test_editar_sin_mandar_los_datos_de_la_planilla_no_los_borra(api, pedido):
    """US-233: el formulario no pide VAL ni +/-, y no se pueden recalcular."""
    fila = pedido["boxscore_propio"]["estadisticas"][0]
    datos = {"dorsal": "00", "titular": True, "valoracion": -3, "masMenos": -12}
    original = copy.deepcopy(pedido)
    fila.update(datos)
    creado = api.post("/api/partidos", json=pedido).json()
    ruta = f"/api/partidos/{creado['idPartido']}"

    def guardado() -> dict:
        (propia,) = api.get(f"{ruta}/boxscore").json()
        return {campo: propia[campo] for campo in datos}

    assert guardado() == datos
    # La misma edicion que manda un formulario que no conoce estos campos
    original["partido"]["idClubVisitante"] = original["rival_totales"]["idClub"] = creado["idClubVisitante"]
    original["nombre_rival_nuevo"] = None
    assert api.put(ruta, json=original).status_code == 200
    assert guardado() == datos

    original["boxscore_propio"]["estadisticas"][0].update({"dorsal": "7", "titular": False, "masMenos": 0})
    assert api.put(ruta, json=original).status_code == 200
    assert guardado() == {"dorsal": "7", "titular": False, "valoracion": -3, "masMenos": 0}


def test_un_dorsal_que_no_es_un_numero_se_rechaza(api, pedido):
    pedido["boxscore_propio"]["estadisticas"][0]["dorsal"] = "4B"

    respuesta = api.post("/api/partidos", json=pedido)

    assert (respuesta.status_code, api.get("/api/partidos").json()) == (422, [])
    assert "dorsal" in respuesta.json()["mensaje"]
