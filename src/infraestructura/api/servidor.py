"""Levanta la API local: un puerto libre en 127.0.0.1, un token por arranque y uvicorn en otro hilo (US-236).

La ventana de escritorio (`infraestructura/escritorio.py`) usa `ServidorLocal`. Para probar la API a mano: `make api`.
"""

import os
import secrets
import socket
import threading
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI

import config.rutas as r
from aplicacion.casos_uso.buscar_actualizacion import BuscarActualizacionUseCase
from aplicacion.casos_uso.omitir_version import OmitirVersionUseCase
from aplicacion.servicios.session_manager import SessionManager
from config.version import VERSION
from infraestructura.api.app import RUTA_DOCS, crear_api
from infraestructura.api.contexto import AvisoVersion, ContextoApi
from infraestructura.composicion import VAR_SIN_AVISO_VERSION
from infraestructura.github_releases_fuente import GithubReleasesFuente
from infraestructura.logger import get_logger
from infraestructura.persistencia.json_estado_aviso_almacen import JsonEstadoAvisoAlmacen
from infraestructura.persistencia.json_sesion_almacen import JsonSesionAlmacen
from infraestructura.security.password_hasher import Pbkdf2PasswordHasher

logger = get_logger(__name__)

HOST = "127.0.0.1"  # solo esta PC: con "0.0.0.0" entraria cualquiera de la red y Windows pediria permiso
ESPERA_ARRANQUE_S = 30.0  # con margen: antes de atender puede tener que copiar y migrar la base
ESPERA_CIERRE_S = 5.0


class ServidorNoArrancoError(RuntimeError):
    """La API no llego a atender. La causa (por ejemplo, una migracion que fallo) va en `__cause__`."""


def generar_token() -> str:
    """Un token nuevo por arranque: 32 bytes al azar, en un texto que se puede poner en una URL."""
    return secrets.token_urlsafe(32)


def url_de_entrada(base: str, token: str) -> str:
    """La direccion que abre la ventana. El token va despues del `#`: el navegador nunca manda esa parte al servidor."""
    return f"{base}/#t={token}"


def contexto_de_escritorio() -> ContextoApi:
    """El contexto real de la app: la base y la sesion de `~/.statspro/`."""
    almacen = JsonSesionAlmacen(Path(r.SESSION_FILE))
    aviso = None
    if os.environ.get(VAR_SIN_AVISO_VERSION) != "1":
        estado = JsonEstadoAvisoAlmacen(Path(r.AVISO_VERSION_FILE))
        aviso = AvisoVersion(
            BuscarActualizacionUseCase(GithubReleasesFuente(), estado, VERSION), OmitirVersionUseCase(estado)
        )
    return ContextoApi(r.DB_FILE, Pbkdf2PasswordHasher(), almacen, SessionManager(almacen), aviso)


class ServidorLocal:
    """Corre una app FastAPI en un hilo aparte, para que la ventana use el hilo principal.

    Se usa con `with`: al entrar, la API ya atiende; al salir, quedo cerrada.
    """

    def __init__(self, app: FastAPI, espera: float = ESPERA_ARRANQUE_S) -> None:
        """
        Args:
            app (FastAPI): La app de `crear_api`.
            espera (float): Segundos maximos hasta que atienda.
        """
        self._app = app
        self._espera = espera
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.bind((HOST, 0))  # puerto 0: el sistema elige uno libre
        # log_config=None: el de uvicorn llama a sys.stdout.isatty(), y en el .exe sin consola stdout es None.
        # Sin el, sus logs van al de la app. access_log: el inicio y el fin ya los loguea MiddlewareAccion.
        self._uvicorn = uvicorn.Server(uvicorn.Config(app, log_config=None, access_log=False))
        self._hilo = threading.Thread(target=self._correr, name="api-local", daemon=True)

    @property
    def url(self) -> str:
        """La direccion de la API, por ejemplo `http://127.0.0.1:53211`."""
        return f"http://{HOST}:{self._socket.getsockname()[1]}"

    def __enter__(self) -> "ServidorLocal":
        self._hilo.start()
        limite = time.monotonic() + self._espera
        while not self._uvicorn.started:
            # Si el hilo murio no va a atender nunca: sin este chequeo la app quedaba colgada (spike, problema 2)
            if not self._hilo.is_alive() or time.monotonic() > limite:
                self._detener()
                raise ServidorNoArrancoError("La API local no arrancó.") from self._app.state.error_arranque
            time.sleep(0.01)
        logger.info("API local atendiendo en %s", self.url, extra={"evento": "api_iniciada"})
        return self

    def __exit__(self, *_: object) -> None:
        self._detener()
        logger.info("API local cerrada", extra={"evento": "api_cerrada"})

    def esperar(self) -> None:
        """Bloquea hasta que la API se cierre. De a ratos, para que Ctrl+C funcione en Windows."""
        while self._hilo.is_alive():
            self._hilo.join(timeout=0.5)

    def _correr(self) -> None:
        try:
            self._uvicorn.run(sockets=[self._socket])
        except BaseException:  # uvicorn sale con SystemExit si no pudo arrancar; en un hilo no lo ve nadie
            logger.exception("El hilo de la API termino con un error", extra={"evento": "error_api"})

    def _detener(self) -> None:
        self._uvicorn.should_exit = True
        self._hilo.join(timeout=ESPERA_CIERRE_S)
        self._socket.close()


def main() -> None:
    """Levanta la API con la documentacion en `/docs`, para desarrollo."""
    token = generar_token()
    with ServidorLocal(crear_api(contexto_de_escritorio(), token, con_docs=True)) as servidor:
        print(f"API:   {servidor.url}/api\nDocs:  {servidor.url}{RUTA_DOCS}\nToken: {token}\n\nCtrl+C para cerrar.")
        try:
            servidor.esperar()
        except KeyboardInterrupt:
            print("Cerrando...")


if __name__ == "__main__":
    main()
