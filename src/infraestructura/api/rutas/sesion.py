"""Cuenta, sesion y club activo (US-104 y US-106)."""

from dataclasses import dataclass

from fastapi import APIRouter

from aplicacion.dtos.auth_dto import LoginDTO, RegistrarDTO, UsuarioDTO
from aplicacion.dtos.club_dto import ClubDTO
from aplicacion.servicios.session_manager import SessionManager
from infraestructura.api.contexto import Contexto, Deps, UsuarioActual
from infraestructura.api.resultados import guardado

router = APIRouter(tags=["Sesión"])


@dataclass
class IniciarSesionPedido(LoginDTO):
    """El login mas la casilla "Recordarme", que no es del caso de uso sino de la sesion."""

    recordar: bool = False


@dataclass
class ElegirClubPedido:
    idClub: int


@dataclass
class SesionRespuesta:
    """Quien esta logueado y con que club trabaja. Los dos en None: hay que mostrar el login."""

    usuario: UsuarioDTO | None
    club_activo: ClubDTO | None


def _estado(sesion: SessionManager) -> SesionRespuesta:
    usuario = sesion.usuario_actual() if sesion.is_authenticated() else None
    return SesionRespuesta(usuario=usuario, club_activo=sesion.club_activo())


@router.get("/sesion")
def ver_sesion(contexto: Contexto) -> SesionRespuesta:
    """La sesion en curso. Es lo primero que pide la interfaz: si se recordo, ya viene abierta."""
    return _estado(contexto.sesion)


@router.post("/sesion")
def iniciar_sesion(pedido: IniciarSesionPedido, deps: Deps) -> SesionRespuesta:
    usuario = deps.login_uc.ejecutar(LoginDTO(email=pedido.email, password=pedido.password))
    deps.sesion.iniciar_sesion(usuario, recordar=pedido.recordar)
    return _estado(deps.sesion)


@router.delete("/sesion", status_code=204)
def cerrar_sesion(contexto: Contexto) -> None:
    """Cierra la sesion y borra la recordada. Sin sesion abierta no falla."""
    contexto.sesion.cerrar_sesion()


@router.put("/sesion/club")
def elegir_club_activo(pedido: ElegirClubPedido, usuario: UsuarioActual, deps: Deps) -> SesionRespuesta:
    """Cambia el club activo. El caso de uso verifica que sea un club del usuario."""
    deps.sesion.set_active_club(deps.cambiar_club_uc.ejecutar(usuario.idUsuario, pedido.idClub))
    return _estado(deps.sesion)


@router.post("/usuarios", status_code=201)
def registrar_usuario(datos: RegistrarDTO, deps: Deps) -> SesionRespuesta:
    """Crea la cuenta y deja la sesion abierta, sin recordarla, como la pantalla de registro."""
    usuario = guardado(deps.registrar_uc.ejecutar(datos), "la cuenta")
    deps.sesion.iniciar_sesion(usuario)
    return _estado(deps.sesion)
