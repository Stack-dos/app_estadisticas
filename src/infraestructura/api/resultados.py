"""Pasa a excepciones los casos de uso que avisan un problema devolviendo None o False (US-236).

La GUI hace lo mismo a mano en cada pantalla. Aca, el manejador de errores les da su codigo HTTP.
"""

from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.api.errores import RecursoNoEncontradoError


def guardado[T](resultado: T | None, que: str) -> T:
    """El resultado de una escritura, o un 503 si la base no guardo nada."""
    if resultado is None:
        raise PersistenciaError(f"No se pudo guardar {que}.")
    return resultado


def encontrado[T](resultado: T | None, que: str) -> T:
    """El resultado de una consulta, o un 404 si no existe."""
    if resultado is None:
        raise RecursoNoEncontradoError(f"No existe {que}.")
    return resultado


def eliminado(se_elimino: bool, que: str) -> None:
    """Un 404 si no habia nada que eliminar."""
    if not se_elimino:
        raise RecursoNoEncontradoError(f"No existe {que}.")
