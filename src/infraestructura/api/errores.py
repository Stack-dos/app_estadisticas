"""Traduce los errores de la app a respuestas HTTP (US-236, AC2).

Todas las respuestas de error tienen la misma forma (`ErrorRespuesta`). El codigo HTTP dice que clase de problema
fue, y `mensaje` es el mismo texto que muestra la GUI: sale de `registrar_error`, que tambien lo deja en el log.
"""

from collections.abc import Sequence
from dataclasses import asdict, dataclass, field

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from dominio import exceptions as ex
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.errores_usuario import registrar_error
from infraestructura.logger import get_logger
from infraestructura.observabilidad import contexto_actual

logger = get_logger(__name__)

CODIGO_TOKEN_INVALIDO = "token_invalido"  # noqa: S105 (es el nombre del error, no un token)
CODIGO_SESION_REQUERIDA = "sesion_requerida"
CODIGO_PEDIDO_INVALIDO = "pedido_invalido"
CODIGO_ERROR_PERSISTENCIA = "error_persistencia"
CODIGO_ERROR_INESPERADO = "error_inesperado"

# 401: no se sabe quien es · 404: no existe · 409: choca con algo que ya esta en la base · 422: el dato no sirve
ESTADO_POR_ERROR: dict[type[ex.ErrorDeDominio], int] = {
    ex.CredencialesInvalidasError: 401,
    ex.ClubNoEncontradoError: 404,
    ex.JugadorNoEncontradoError: 404,
    ex.CompetenciaNoEncontradaError: 404,
    ex.CategoriaNoEncontradaError: 404,
    ex.InscripcionNoEncontradaError: 404,
    ex.ListaBuenaFeNoEncontradaError: 404,
    ex.InscripcionDuplicadaError: 409,
    ex.CategoriaDuplicadaError: 409,
    ex.JugadorYaEnListaError: 409,
    ex.VinculoSuperpuestoError: 409,
    ex.EmailYaRegistradoError: 409,
    ex.ClubYaExisteError: 409,
    ex.VinculoActivoExistenteError: 409,
    ex.CategoriaYaHabilitadaError: 409,
    ex.CategoriaConInscripcionesError: 409,
    ex.CompetenciaEnUsoError: 409,
    ex.CategoriaEnUsoError: 409,
    ex.InscripcionEnUsoError: 409,
    ex.JugadorEnUsoError: 409,
    ex.JugadoresConPartidoEnComunError: 409,
    ex.ClubEnUsoError: 409,
    ex.PartidoYaCargadoError: 409,
    ex.JugadorNoPerteneceAlClubError: 422,
    ex.JugadorNoEstaEnListaError: 422,
    ex.JugadorSinVinculoActivoError: 422,
    ex.DatoInvalidoError: 422,
    ex.CategoriaNoHabilitadaError: 422,
    ex.CuartosInconsistentesError: 422,
    ex.JugadorAmbiguoError: 422,
    ex.FormatoArchivoInvalidoError: 422,
}


class SesionRequeridaError(Exception):
    """El pedido necesita un usuario logueado y no hay ninguno."""


class RecursoNoEncontradoError(ex.ErrorDeDominio):
    """El id del pedido no existe y el caso de uso lo informa sin lanzar (devuelve None o False)."""


@dataclass(frozen=True)
class DetalleCampo:
    """Un campo del pedido que no tiene la forma esperada."""

    campo: str
    detalle: str


@dataclass(frozen=True)
class ErrorRespuesta:
    """El cuerpo de toda respuesta de error.

    `codigo` es para el programa que llama (no cambia si se corrige un texto) y `mensaje`, para el usuario.
    `correlation_id` es el que hay que buscar en el log.
    """

    codigo: str
    mensaje: str
    correlation_id: str | None = None
    campos: list[DetalleCampo] = field(default_factory=list)


def respuesta_error(estado: int, codigo: str, mensaje: str, campos: Sequence[DetalleCampo] = ()) -> JSONResponse:
    """Arma la respuesta con el `correlation_id` del pedido en curso."""
    accion = contexto_actual()
    cuerpo = ErrorRespuesta(codigo, mensaje, accion.correlation_id if accion else None, list(campos))
    return JSONResponse(asdict(cuerpo), status_code=estado)


def respuesta_error_inesperado(error: Exception) -> JSONResponse:
    """El 500 de un bug: el traceback queda en el log y nunca en la respuesta. Se llama dentro de un `except`."""
    return respuesta_error(500, CODIGO_ERROR_INESPERADO, registrar_error(error))


def registrar_manejadores(app: FastAPI) -> None:
    """Conecta cada tipo de excepcion con su respuesta.

    Son `async` a proposito: FastAPI corre los que no lo son en otro hilo, donde `logger.exception` no encuentra
    la excepcion en curso y el log queda sin traceback.
    """

    @app.exception_handler(ex.ErrorDeDominio)
    async def error_de_dominio(_: Request, error: ex.ErrorDeDominio) -> JSONResponse:
        estado = 404 if isinstance(error, RecursoNoEncontradoError) else ESTADO_POR_ERROR.get(type(error), 422)
        return respuesta_error(estado, type(error).__name__, registrar_error(error))

    @app.exception_handler(PersistenciaError)
    async def error_de_persistencia(_: Request, error: PersistenciaError) -> JSONResponse:
        return respuesta_error(503, CODIGO_ERROR_PERSISTENCIA, registrar_error(error))

    @app.exception_handler(SesionRequeridaError)
    async def sin_sesion(_: Request, __: SesionRequeridaError) -> JSONResponse:
        return respuesta_error(401, CODIGO_SESION_REQUERIDA, "Iniciá sesión para continuar.")

    @app.exception_handler(RequestValidationError)
    async def pedido_invalido(_: Request, error: RequestValidationError) -> JSONResponse:
        # El error de Pydantic trae el valor recibido ("input"), que puede ser una contraseña: no se copia
        campos = [
            DetalleCampo(".".join(str(parte) for parte in e["loc"][1:]) or str(e["loc"][0]), e["type"])
            for e in error.errors()
        ]
        logger.warning("Pedido con formato invalido", extra={"evento": CODIGO_PEDIDO_INVALIDO})
        nombres = ", ".join(c.campo for c in campos)
        return respuesta_error(422, CODIGO_PEDIDO_INVALIDO, f"Hay datos con un formato inválido: {nombres}.", campos)

    @app.exception_handler(HTTPException)
    async def error_http(_: Request, error: HTTPException) -> JSONResponse:
        # Los que lanza el framework: ruta inexistente (404) o metodo no permitido (405)
        respuesta = respuesta_error(error.status_code, f"http_{error.status_code}", str(error.detail))
        respuesta.headers.update(error.headers or {})
        return respuesta
