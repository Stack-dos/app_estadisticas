"""Arma la app sobre una base de prueba. Se importa directo: pytest agrega la carpeta del test al `sys.path`."""

import sqlite3

from aplicacion.servicios.sesion_almacen import SesionAlmacen
from aplicacion.servicios.session_manager import SessionManager
from dominio.servicios.password_hasher import PasswordHasher
from infraestructura.composicion import Dependencias, armar_dependencias, restaurar_sesion


def construir_dependencias(
    conexion: sqlite3.Connection, hasher: PasswordHasher, almacen: SesionAlmacen
) -> Dependencias:
    """Los casos de uso con la sesion recordada ya restaurada, como al abrir la app.

    Llamarla dos veces con la misma base y el mismo archivo simula cerrarla y volver a abrirla.
    """
    sesion = SessionManager(almacen)
    restaurar_sesion(conexion, almacen, sesion)
    return armar_dependencias(conexion, hasher, sesion)
