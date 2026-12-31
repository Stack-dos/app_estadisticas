"""Cuenta, sesion y club activo por HTTP (US-236 AC4: igual que en la US-106)."""

import pytest
from ayudantes_api import USUARIO

from aplicacion.dtos.club_dto import CrearClubDTO
from infraestructura.composicion import armar_dependencias
from infraestructura.persistencia.database_manager import SQLiteManager

LOGIN = {"email": USUARIO["email"], "password": USUARIO["password"]}
VACIA = {"usuario": None, "club_activo": None}


@pytest.fixture
def club(api_con_sesion) -> dict[str, object]:
    """Un club del usuario logueado."""
    contexto = api_con_sesion.app.state.contexto
    gestor = SQLiteManager(contexto.ruta_db, "", "")
    deps = armar_dependencias(gestor.connect(), contexto.hasher, contexto.sesion)
    creado = deps.crear_club_uc.ejecutar(CrearClubDTO(nombre="Atenas"), contexto.sesion.usuario_actual().idUsuario)
    gestor.close_connection()
    return {"idClub": creado.idClub, "nombre": creado.nombre}


def test_registrarse_abre_la_sesion_y_no_devuelve_la_contrasenia(api):
    respuesta = api.post("/api/usuarios", json=USUARIO)

    assert respuesta.status_code == 201
    assert respuesta.json()["usuario"] == {"idUsuario": 1, "nombre": "Ana", "email": "ana@club.com"}
    assert api.get("/api/sesion").json() == respuesta.json()


def test_registrar_un_email_repetido_da_409(api_con_sesion):
    respuesta = api_con_sesion.post("/api/usuarios", json=USUARIO)

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (409, "EmailYaRegistradoError")


def test_registrar_un_dato_invalido_da_422_con_el_mensaje_del_dominio(api):
    respuesta = api.post("/api/usuarios", json={**USUARIO, "password": "123"})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (422, "DatoInvalidoError")
    assert "6" in respuesta.json()["mensaje"]


def test_login_con_la_contrasenia_equivocada_da_401_y_no_abre_la_sesion(api_con_sesion):
    api_con_sesion.delete("/api/sesion")

    respuesta = api_con_sesion.post("/api/sesion", json={**LOGIN, "password": "otra-clave"})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (401, "CredencialesInvalidasError")
    assert api_con_sesion.get("/api/sesion").json() == VACIA


def test_sin_sesion_elegir_club_da_401_distinto_al_del_token(api):
    respuesta = api.put("/api/sesion/club", json={"idClub": 1})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (401, "sesion_requerida")


def test_elegir_el_club_activo(api_con_sesion, club):
    respuesta = api_con_sesion.put("/api/sesion/club", json={"idClub": club["idClub"]})

    assert respuesta.status_code == 200
    assert api_con_sesion.get("/api/sesion").json()["club_activo"] == club


def test_elegir_un_club_ajeno_da_404(api_con_sesion):
    respuesta = api_con_sesion.put("/api/sesion/club", json={"idClub": 99})

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (404, "ClubNoEncontradoError")


def test_con_recordarme_la_sesion_y_el_club_siguen_al_reabrir_la_app(abrir_api, api_con_sesion, club):
    api_con_sesion.post("/api/sesion", json={**LOGIN, "recordar": True})
    api_con_sesion.put("/api/sesion/club", json={"idClub": club["idClub"]})

    sesion = abrir_api().get("/api/sesion").json()

    assert sesion["usuario"]["email"] == USUARIO["email"]
    assert sesion["club_activo"] == club


def test_sin_recordarme_al_reabrir_hay_que_loguearse(abrir_api, api_con_sesion):
    api_con_sesion.post("/api/sesion", json=LOGIN)

    assert abrir_api().get("/api/sesion").json() == VACIA


def test_cerrar_sesion_borra_la_recordada_y_se_puede_repetir(abrir_api, api_con_sesion):
    api_con_sesion.post("/api/sesion", json={**LOGIN, "recordar": True})

    assert api_con_sesion.delete("/api/sesion").status_code == 204
    assert api_con_sesion.delete("/api/sesion").status_code == 204
    assert abrir_api().get("/api/sesion").json() == VACIA
