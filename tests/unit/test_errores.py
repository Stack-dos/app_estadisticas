"""Tests del manejador comun de errores de la GUI (US-105). Usan un ft.Text suelto, sin ventana."""

import logging
import sqlite3

import pytest

from dominio.exceptions import CredencialesInvalidasError, EmailYaRegistradoError, JugadorNoEncontradoError
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.ui.flet.errores import (
    MENSAJE_ERROR_INESPERADO,
    MENSAJE_REINTENTAR,
    crear_etiqueta_error,
    ejecutar_mostrando_errores,
)


@pytest.fixture
def etiqueta():
    return crear_etiqueta_error()


def _lanzar(excepcion: Exception):
    def accion() -> None:
        raise excepcion

    return accion


def test_accion_exitosa_se_ejecuta_y_deja_la_etiqueta_vacia(etiqueta):
    llamadas = []

    ejecutar_mostrando_errores(lambda: llamadas.append(1), etiqueta, nombre="prueba.accion")

    assert llamadas == [1]
    assert etiqueta.value == ""


def test_error_de_dominio_muestra_su_mensaje(etiqueta):
    ejecutar_mostrando_errores(
        _lanzar(EmailYaRegistradoError("El email 'a@b.com' ya esta registrado")), etiqueta, nombre="prueba.accion"
    )

    assert etiqueta.value == "El email 'a@b.com' ya esta registrado"


def test_error_de_dominio_queda_en_el_log_como_warning(etiqueta, caplog):
    with caplog.at_level(logging.WARNING):
        ejecutar_mostrando_errores(
            _lanzar(CredencialesInvalidasError("Email o contraseña incorrectos")), etiqueta, nombre="prueba.accion"
        )

    assert any(r.levelno == logging.WARNING and "CredencialesInvalidasError" in r.getMessage() for r in caplog.records)


def test_el_mensaje_del_error_de_dominio_no_llega_al_log(etiqueta, caplog):
    # El mensaje lleva el nombre del jugador (menor de edad): se ve en pantalla, pero no queda en app.log
    mensaje = "No se encontro al jugador 'Zoilo Inventado'"

    with caplog.at_level(logging.DEBUG):
        ejecutar_mostrando_errores(_lanzar(JugadorNoEncontradoError(mensaje)), etiqueta, nombre="prueba.accion")

    assert etiqueta.value == mensaje
    assert "Zoilo Inventado" not in caplog.text
    assert "JugadorNoEncontradoError" in caplog.text


def test_error_inesperado_muestra_mensaje_generico_sin_detalles(etiqueta):
    ejecutar_mostrando_errores(
        _lanzar(RuntimeError("detalle interno: tabla usuario")), etiqueta, nombre="prueba.accion"
    )

    assert etiqueta.value == MENSAJE_ERROR_INESPERADO
    assert "tabla usuario" not in etiqueta.value


def test_error_inesperado_deja_el_traceback_en_el_log(etiqueta, caplog):
    with caplog.at_level(logging.ERROR):
        ejecutar_mostrando_errores(_lanzar(RuntimeError("bug")), etiqueta, nombre="prueba.accion")

    registro = next(r for r in caplog.records if r.levelno == logging.ERROR)
    assert registro.exc_info is not None


def test_un_reintento_exitoso_borra_el_error_anterior(etiqueta):
    ejecutar_mostrando_errores(_lanzar(EmailYaRegistradoError("repetido")), etiqueta, nombre="prueba.accion")

    ejecutar_mostrando_errores(lambda: None, etiqueta, nombre="prueba.accion")

    assert etiqueta.value == ""


def test_la_contrasenia_de_la_accion_no_llega_al_log(etiqueta, caplog):
    password = "secreta123"

    def accion() -> None:
        _ = password  # la accion usa la contraseña, pero el manejador solo loguea la excepcion
        raise CredencialesInvalidasError("Email o contraseña incorrectos")

    with caplog.at_level(logging.DEBUG):
        ejecutar_mostrando_errores(accion, etiqueta, nombre="prueba.accion")

    assert password not in caplog.text


def _error_de_base() -> PersistenciaError:
    try:
        raise sqlite3.OperationalError("database is locked")
    except sqlite3.OperationalError as e:
        try:
            raise PersistenciaError("No se pudo guardar el jugador.") from e
        except PersistenciaError as error:
            return error


def test_error_de_persistencia_dice_que_fallo_y_que_no_hubo_cambios(etiqueta):
    ejecutar_mostrando_errores(_lanzar(_error_de_base()), etiqueta, nombre="prueba.accion")

    assert etiqueta.value == f"No se pudo guardar el jugador. {MENSAJE_REINTENTAR}"
    assert "locked" not in etiqueta.value


def test_error_de_persistencia_deja_la_causa_de_sqlite_en_el_log(etiqueta, caplog):
    with caplog.at_level(logging.ERROR):
        ejecutar_mostrando_errores(_lanzar(_error_de_base()), etiqueta, nombre="prueba.accion")

    (registro,) = [r for r in caplog.records if getattr(r, "evento", None) == "error_persistencia"]
    assert isinstance(registro.exc_info[1].__cause__, sqlite3.OperationalError)
