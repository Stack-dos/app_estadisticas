"""Que ve el usuario y que queda en el log cuando una accion falla (US-105, F09).

Lo comparten las dos interfaces, la GUI de Flet y la API local (US-236): el mismo error da el mismo mensaje.
"""

import config.rutas as r
from dominio.exceptions import ErrorDeDominio
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.logger import get_logger
from infraestructura.persistencia.migraciones import MigracionError

logger = get_logger(__name__)

# La ruta sale de config.rutas: escrita a mano quedo desactualizada cuando el log se mudo a ~/.statspro (US-109)
MENSAJE_ERROR_INESPERADO = f"Ocurrió un error inesperado. El detalle quedó en {r.APP_LOG_FILE}."
MENSAJE_REINTENTAR = (
    f"No se hizo ningún cambio. Probá de nuevo; si sigue pasando, el detalle quedó en {r.APP_LOG_FILE}."
)


def registrar_error(error: Exception) -> str:
    """
    Deja `error` en el log sin datos personales y devuelve el mensaje que ve el usuario.

    - `ErrorDeDominio`: al log va solo su tipo. El mensaje suele llevar lo que cargo el usuario
      (el nombre de un jugador, menor de edad) y el log se adjunta en los reportes de bugs.
    - `PersistenciaError`: va con su traceback (la causa es el error de SQLite), y el usuario ve que
      operacion fallo y que no hubo cambios (F09).
    - Cualquier otra excepcion es un bug: va con su traceback, y el usuario ve un mensaje generico.

    Se llama dentro de un `except`: `logger.exception` toma el traceback de la excepcion que se esta manejando.

    Args:
        error (Exception): La excepcion atrapada.

    Returns:
        str: El mensaje para mostrar al usuario.
    """
    tipo = type(error).__name__
    if isinstance(error, ErrorDeDominio):
        logger.warning("Error de dominio: %s", tipo, extra={"evento": "error_dominio", "tipo": tipo})
        return str(error)
    if isinstance(error, PersistenciaError):
        # El mensaje dice que operacion fallo; la causa (el error de SQLite) va encadenada en el traceback (F09).
        logger.exception("La base rechazo una escritura", extra={"evento": "error_persistencia", "tipo": tipo})
        return f"{error} {MENSAJE_REINTENTAR}"
    logger.exception("Error inesperado", extra={"evento": "error_inesperado", "tipo": tipo})
    return MENSAJE_ERROR_INESPERADO


def texto_error_migracion(err: MigracionError) -> str:
    """El texto que ve el usuario cuando falla la migracion (F11).

    No promete que los datos quedaron intactos: si ya se habia copiado la base, una migracion pudo haberse
    aplicado antes de la que fallo. En ese caso dice donde esta la copia.
    """
    partes = [f"No se pudo iniciar StatsPro porque falló la actualización de la base de datos.\n\nDetalle: {err}"]
    if err.copia is not None:
        partes.append(
            f"Antes de actualizar se guardó una copia de tus datos en:\n{err.copia}\n"
            "Si la base quedó a medias, se puede volver a esa copia."
        )
    partes.append(f"Revisá el log en:\n{r.APP_LOG_FILE}")
    return "\n\n".join(partes)
