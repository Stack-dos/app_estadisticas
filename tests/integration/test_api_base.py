"""Lo comun a toda la API (US-236): el token, la forma de los errores, el correlation_id y la documentacion."""

import re
import sqlite3

import pytest
from ayudantes_api import TOKEN
from fastapi.testclient import TestClient

import dominio.exceptions as ex
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.api.app import crear_api
from infraestructura.api.contexto import obtener_deps
from infraestructura.api.errores import ESTADO_POR_ERROR
from infraestructura.errores_usuario import MENSAJE_ERROR_INESPERADO

SIN_TOKEN = {"Authorization": ""}


# --- AC3: el token


@pytest.mark.parametrize("autorizacion", ["", "Bearer otro", TOKEN, f"Basic {TOKEN}", f"Bearer {TOKEN}x", "Bearer ñ"])
def test_sin_el_token_correcto_devuelve_401(api, autorizacion):
    respuesta = api.get("/api/version", headers={"Authorization": autorizacion.encode("latin-1")})

    assert respuesta.status_code == 401
    assert respuesta.json()["codigo"] == "token_invalido"


def test_ninguna_ruta_registrada_responde_sin_token(api):
    for ruta, metodos in api.app.openapi()["paths"].items():
        for metodo in metodos:
            respuesta = api.request(metodo, ruta.replace("{", "").replace("}", ""), headers=SIN_TOKEN)
            assert respuesta.status_code == 401, f"{metodo} {ruta}"


def test_sin_token_una_ruta_que_no_existe_tambien_da_401(api):
    """Sin el token no se puede ni averiguar que rutas hay."""
    assert api.get("/api/inventada", headers=SIN_TOKEN).status_code == 401


def test_la_documentacion_esta_apagada_por_defecto_y_en_desarrollo_se_abre_sin_token(api):
    assert api.get("/docs").status_code == 404
    assert api.get("/openapi.json").status_code == 404

    desarrollo = TestClient(crear_api(api.app.state.contexto, TOKEN, con_docs=True))
    assert desarrollo.get("/docs").status_code == 200
    assert desarrollo.get("/openapi.json").status_code == 200
    assert desarrollo.get("/api/version").status_code == 401


def test_sin_sesion_solo_responden_la_version_la_cuenta_y_el_login(api):
    publicas = {"ver_version", "buscar_version_nueva", "omitir_version", "ver_sesion", "iniciar_sesion"}
    publicas |= {"cerrar_sesion", "registrar_usuario"}

    for ruta, metodos in api.app.openapi()["paths"].items():
        for metodo, operacion in metodos.items():
            if operacion["operationId"] in publicas:
                continue
            # Los ids van con un numero: la sesion se mira igual, antes de tocar la base
            respuesta = api.request(metodo, re.sub(r"{\w+}", "1", ruta))
            assert (respuesta.status_code, respuesta.json()["codigo"]) in {
                (401, "sesion_requerida"),
                (422, "pedido_invalido"),
            }, f"{metodo} {ruta}"


# --- AC2: los errores


def _api_que_falla_con(api: TestClient, error: Exception) -> TestClient:
    def fallar() -> None:
        raise error

    api.app.dependency_overrides[obtener_deps] = fallar
    return api


def test_un_error_inesperado_da_500_sin_traceback_y_queda_en_el_log_con_su_correlation_id(api, registros_log):
    _api_que_falla_con(api, KeyError("detalle interno"))

    respuesta = api.post("/api/sesion", json={"email": "a@b.com", "password": "secreta123"})

    assert respuesta.status_code == 500
    assert respuesta.json()["codigo"] == "error_inesperado"
    assert respuesta.json()["mensaje"] == MENSAJE_ERROR_INESPERADO
    assert "detalle interno" not in respuesta.text
    registro = next(reg for reg in registros_log if getattr(reg, "evento", None) == "error_inesperado")
    assert "KeyError" in registro.exc_text
    assert registro.correlation_id == respuesta.json()["correlation_id"] == respuesta.headers["X-Correlation-ID"]


def test_si_la_base_rechaza_la_escritura_da_503_y_la_causa_queda_en_el_log(api, registros_log):
    error = PersistenciaError("No se pudo guardar el club.")
    error.__cause__ = sqlite3.OperationalError("database is locked")
    _api_que_falla_con(api, error)

    respuesta = api.post("/api/sesion", json={"email": "a@b.com", "password": "secreta123"})

    assert respuesta.status_code == 503
    assert respuesta.json()["mensaje"].startswith("No se pudo guardar el club. No se hizo ningún cambio.")
    assert "locked" not in respuesta.text
    registro = next(reg for reg in registros_log if getattr(reg, "evento", None) == "error_persistencia")
    assert "database is locked" in registro.exc_text


def test_un_pedido_mal_formado_dice_que_campo_esta_mal_sin_repetir_el_valor(api, registros_log):
    respuesta = api.post("/api/sesion", json={"email": "a@b.com", "password": ["clave-privada"]})

    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "pedido_invalido"
    assert [c["campo"] for c in respuesta.json()["campos"]] == ["password"]
    assert "clave-privada" not in respuesta.text
    assert all("clave-privada" not in reg.getMessage() for reg in registros_log)


def test_los_errores_del_framework_tienen_la_misma_forma(api):
    inexistente, metodo = api.get("/api/inventada"), api.patch("/api/version")

    assert (inexistente.status_code, inexistente.json()["codigo"]) == (404, "http_404")
    assert (metodo.status_code, metodo.json()["codigo"]) == (405, "http_405")
    assert metodo.headers["allow"] == "GET, HEAD"  # FastAPI suma HEAD a toda ruta GET desde la 0.170


def test_todo_error_de_dominio_tiene_decidido_su_codigo_http():
    """Al agregar una excepcion hay que elegir su codigo: si falta en la tabla, este test lo avisa."""
    definidas = {
        c
        for c in vars(ex).values()
        if isinstance(c, type) and issubclass(c, ex.ErrorDeDominio) and c is not ex.ErrorDeDominio
    }
    assert definidas == set(ESTADO_POR_ERROR)


# --- Logs


def test_cada_pedido_loguea_inicio_y_fin_con_un_correlation_id_propio(api, registros_log):
    primero, segundo = api.get("/api/version"), api.get("/api/version")

    def eventos(respuesta) -> list[str]:
        id_accion = respuesta.headers["X-Correlation-ID"]
        return [reg.evento for reg in registros_log if reg.correlation_id == id_accion and hasattr(reg, "evento")]

    assert primero.headers["X-Correlation-ID"] != segundo.headers["X-Correlation-ID"]
    assert eventos(primero) == eventos(segundo) == ["accion_inicio", "accion_fin"]


def test_el_log_del_caso_de_uso_tiene_el_correlation_id_del_pedido(api_con_sesion, registros_log):
    """El caso de uso corre en otro hilo: la ContextVar tiene que llegar hasta ahi."""
    respuesta = api_con_sesion.delete("/api/sesion")

    registro = next(reg for reg in registros_log if getattr(reg, "evento", None) == "logout")
    assert registro.correlation_id == respuesta.headers["X-Correlation-ID"]


def test_los_parametros_de_la_url_no_llegan_al_log(api, registros_log):
    api.get("/api/version", params={"texto": "Apellido Privado"})

    propios = [reg for reg in registros_log if reg.name.startswith("infraestructura.api")]
    assert propios
    assert all("Privado" not in str(reg.__dict__) for reg in propios)


# --- Documentacion


def test_cada_operacion_tiene_un_nombre_unico(api):
    """De ese nombre sale el del cliente en TypeScript (US-237)."""
    ids = [op["operationId"] for metodos in api.app.openapi()["paths"].values() for op in metodos.values()]
    assert len(ids) == len(set(ids))
