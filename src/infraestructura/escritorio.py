"""La aplicacion de escritorio: levanta la API local y abre la ventana con el front (US-242, ADR-014).

    main.py -> ServidorLocal (migra la base y atiende) -> ventana de pywebview -> front

La ventana usa el navegador del sistema: WebView2 en Windows y WebKitGTK en Linux.
"""

import html
import sys
import webbrowser
from pathlib import Path

import webview

import config.rutas as r
from infraestructura.api.app import crear_api
from infraestructura.api.front import agregar_front
from infraestructura.api.servidor import (
    ServidorLocal,
    ServidorNoArrancoError,
    contexto_de_escritorio,
    generar_token,
    url_de_entrada,
)
from infraestructura.errores_usuario import texto_error_migracion
from infraestructura.logger import get_logger
from infraestructura.persistencia.migraciones import MigracionError

logger = get_logger(__name__)

TITULO = "StatsPro"
ANCHO, ALTO = 1280, 720
MINIMO = (960, 600)
FONDO = "#0c1614"  # el del tema oscuro: sin esto la ventana aparece blanca hasta que carga el front
URL_WEBVIEW2 = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"  # el instalador chico de Microsoft


def ejecutar() -> None:
    """Abre la app y bloquea hasta que se cierra la ventana. Si algo falla, lo muestra y queda en el log."""
    logger.info("Iniciando la interfaz grafica")
    try:
        if not hay_navegador():
            logger.error("Falta WebView2", extra={"evento": "error_arranque"})
            ofrecer_webview2()
            return
        if not Path(r.FRONT_DIR, "index.html").is_file():  # solo pasa desde el repo: la app instalada ya lo trae
            mostrar_error("Falta compilar la interfaz. En la carpeta del proyecto:\n\ncd web && npm run build")
            return
        token = generar_token()
        api = crear_api(contexto_de_escritorio(), token)
        with ServidorLocal(agregar_front(api, Path(r.FRONT_DIR))) as servidor:
            abrir_ventana(url_de_entrada(servidor.url, token))
    except Exception as error:
        # En el .exe no hay consola: lo que no quede en el log y en pantalla no se ve en ningun lado
        logger.exception("La app termino con un error", extra={"evento": "error_arranque"})
        mostrar_error(explicar(error))
    finally:
        logger.info("Interfaz grafica cerrada")


def explicar(error: Exception) -> str:
    """Lo que lee el usuario cuando la app no pudo abrir."""
    causa = error.__cause__ if isinstance(error, ServidorNoArrancoError) else error
    if isinstance(causa, MigracionError):
        return texto_error_migracion(causa)
    return f"Ocurrió un error inesperado. El detalle quedó en el log:\n{r.APP_LOG_FILE}"


def abrir_ventana(url: str) -> None:
    """Bloquea hasta que se cierra."""
    webview.create_window(
        TITULO, url, width=ANCHO, height=ALTO, min_size=MINIMO, background_color=FONDO, text_select=True
    )
    webview.start()


def hay_navegador() -> bool:
    """Si esta WebView2. Cuando falta, pywebview usa Internet Explorer sin avisar, y ahi el front no anda."""
    if sys.platform != "win32":
        return True
    from webview.platforms import winforms

    return bool(winforms.is_chromium)


def ofrecer_webview2() -> None:
    """El instalador ya lo pone solo. Esto es para el .zip portable, o si se instalo sin internet."""
    if _preguntar(
        "A esta computadora le falta un componente gratuito de Microsoft para poder mostrar StatsPro.\n\n"
        "Tocá Aceptar para descargarlo. Cuando termine, abrí el archivo descargado, esperá a que se instale y volvé "
        "a abrir StatsPro.\n\nTus datos no se tocan."
    ):
        webbrowser.open(URL_WEBVIEW2)


def mostrar_error(detalle: str) -> None:
    """Un mensaje en su propia ventana, sin abrir la app. En Windows no usa pywebview, que puede ser lo que fallo."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, detalle, "No se pudo abrir StatsPro", 0x10)  # MB_ICONERROR
        return
    print(detalle, file=sys.stderr)
    cuerpo = f"<body style='font-family:sans-serif;padding:1rem;white-space:pre-wrap'>{html.escape(detalle)}</body>"
    webview.create_window("No se pudo abrir StatsPro", html=cuerpo, width=620, height=360, text_select=True)
    webview.start()


def _preguntar(texto: str) -> bool:
    """Aceptar o Cancelar, con una ventana de Windows."""
    if sys.platform != "win32":
        return False
    import ctypes

    return bool(ctypes.windll.user32.MessageBoxW(None, texto, TITULO, 0x01 | 0x40) == 1)  # OKCANCEL, icono de info
