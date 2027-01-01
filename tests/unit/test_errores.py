"""Que ve el usuario y que queda en el log cuando una accion falla (US-105, F09)."""

import logging
import sqlite3

from dominio.exceptions import JugadorNoEncontradoError
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.errores_usuario import MENSAJE_ERROR_INESPERADO, MENSAJE_REINTENTAR, registrar_error


def _registrar(error: Exception, causa: Exception | None = None) -> str:
    """Como en la app: `registrar_error` se llama dentro del `except`."""
    try:
        raise error from causa
    except Exception as e:
        return registrar_error(e)


def test_el_error_de_dominio_se_muestra_pero_al_log_va_solo_su_tipo(caplog):
    # El mensaje lleva el nombre del jugador (menor de edad): se ve en pantalla, pero no queda en app.log
    mensaje = "No se encontro al jugador 'Zoilo Inventado'"

    with caplog.at_level(logging.DEBUG):
        assert _registrar(JugadorNoEncontradoError(mensaje)) == mensaje

    (registro,) = caplog.records
    assert registro.levelno == logging.WARNING
    assert "JugadorNoEncontradoError" in registro.getMessage()
    assert "Zoilo Inventado" not in caplog.text


def test_el_error_inesperado_muestra_un_mensaje_generico_y_deja_el_traceback_en_el_log(caplog):
    with caplog.at_level(logging.ERROR):
        assert _registrar(RuntimeError("detalle interno: tabla usuario")) == MENSAJE_ERROR_INESPERADO

    (registro,) = caplog.records
    assert registro.exc_info is not None


def test_el_error_de_persistencia_dice_que_fallo_y_deja_la_causa_de_sqlite_en_el_log(caplog):
    with caplog.at_level(logging.ERROR):
        mensaje = _registrar(
            PersistenciaError("No se pudo guardar el jugador."), sqlite3.OperationalError("database is locked")
        )

    assert mensaje == f"No se pudo guardar el jugador. {MENSAJE_REINTENTAR}"
    (registro,) = caplog.records
    assert isinstance(registro.exc_info[1].__cause__, sqlite3.OperationalError)
