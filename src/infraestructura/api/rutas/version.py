"""Version de la app y aviso de version nueva. No piden sesion: el aviso aparece tambien en el login."""

from dataclasses import dataclass

from fastapi import APIRouter

from aplicacion.dtos.version_dto import VersionPublicadaDTO
from config.version import VERSION
from infraestructura.api.contexto import Contexto

router = APIRouter(prefix="/version", tags=["Versión"])


@dataclass
class VersionRespuesta:
    version: str


@dataclass
class OmitirVersionPedido:
    tag: str


@router.get("")
def ver_version() -> VersionRespuesta:
    return VersionRespuesta(version=VERSION)


@router.get("/nueva")
def buscar_version_nueva(contexto: Contexto) -> VersionPublicadaDTO | None:
    """La version a avisar, o `null` si no hay ninguna. Consulta GitHub como maximo una vez por dia."""
    return contexto.aviso_version.buscar_uc.ejecutar() if contexto.aviso_version else None


@router.post("/omitida", status_code=204)
def omitir_version(pedido: OmitirVersionPedido, contexto: Contexto) -> None:
    """No volver a avisar de esa version."""
    if contexto.aviso_version:
        contexto.aviso_version.omitir_uc.ejecutar(pedido.tag)
