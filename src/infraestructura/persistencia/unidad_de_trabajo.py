"""Unidad de trabajo sobre SQLite (F08).

Regla: los repositorios escriben, pero **nunca confirman** (no llaman a `commit()` ni usan `with conexion:`).
Confirma el caso de uso, una sola vez, con esta clase:

    with uow.transaccion():
        repo_club.guardar(...)
        repo_jugador.guardar(...)
    # si el bloque termina bien: un commit de todo junto
    # si lanza una excepcion:     un rollback de todo

Funciona porque los repositorios y la unidad de trabajo reciben **la misma conexion**
(ver `construir_dependencias` en `app.py`): todo lo que se escribe por una conexion queda en su transaccion
hasta que alguien hace `commit()` o `rollback()`.
"""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager

from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.repositorios.persistencia_error import PersistenciaError


class SqliteUnidadDeTrabajo(UnidadDeTrabajo):
    """Implementacion del puerto sobre la conexion que comparten los repositorios."""

    def __init__(self, conexion: sqlite3.Connection):
        self._conexion = conexion
        # Cuantos `with transaccion()` hay abiertos uno adentro de otro. Pasa cuando un caso de uso usa a otro
        # (ImportarListaBuenaFe usa CrearClub): solo el de afuera confirma o deshace.
        self._abiertas = 0

    @contextmanager
    def transaccion(self) -> Iterator[None]:
        self._abiertas += 1
        es_la_de_afuera = self._abiertas == 1
        try:
            yield
        except BaseException:
            if es_la_de_afuera:
                self._conexion.rollback()
            raise
        else:
            if es_la_de_afuera:
                self._confirmar()
        finally:
            self._abiertas -= 1

    def _confirmar(self) -> None:
        try:
            self._conexion.commit()
        except sqlite3.Error as e:  # por ejemplo, la base bloqueada por otro programa
            self._conexion.rollback()
            raise PersistenciaError("No se pudieron guardar los cambios.") from e
