import logging

from aplicacion.dtos.auth_dto import RegistrarDTO, UsuarioDTO
from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.entidades.usuario import Usuario
from dominio.exceptions import DatoInvalidoError, EmailYaRegistradoError
from dominio.repositorios.usuario_repositorio import UsuarioRepositorio
from dominio.servicios.password_hasher import PasswordHasher
from utils import id_persistido

LONGITUD_MINIMA_PASSWORD = 6


# logging de la biblioteca estandar: el correlation_id lo agrega el handler (US-110).
logger = logging.getLogger(__name__)


class RegistrarEntrenadorUseCase:
    def __init__(self, repo: UsuarioRepositorio, hasher: PasswordHasher, unidad_de_trabajo: UnidadDeTrabajo):
        """
        Caso de uso para registrar a un nuevo usuario entrenador.

        Args:
            repo (UsuarioRepositorio): Repositorio de usuarios.
            hasher (PasswordHasher): Servicio de hashing y verificacion de contraseñas.
            unidad_de_trabajo (UnidadDeTrabajo): Transaccion de las escrituras (F08).
        """
        self.repo = repo
        self.hasher = hasher
        self._unidad_de_trabajo = unidad_de_trabajo

    def ejecutar(self, dto: RegistrarDTO) -> UsuarioDTO | None:
        """
        Registra un entrenador en el sistema tras validar sus datos y hashear la contraseña.

        Args:
            dto (RegistrarDTO): Datos de registro (nombre, email, password).

        Raises:
            TypeError: Si la contraseña, nombre o email no son cadenas de caracteres.
            DatoInvalidoError: Si la contraseña tiene menos de 6 caracteres, el nombre está vacío
                o el email no tiene formato válido.
            EmailYaRegistradoError: Si ya existe un usuario con el mismo email registrado.

        Returns:
            UsuarioDTO | None: DTO del usuario registrado con su ID asignado, o None si no se pudo guardar.
        """
        with self._unidad_de_trabajo.transaccion():
            if not isinstance(dto.password, str):
                raise TypeError(f"password debe ser str, recibido {type(dto.password).__name__}")
            if len(dto.password) < LONGITUD_MINIMA_PASSWORD:
                raise DatoInvalidoError(f"La contraseña debe tener al menos {LONGITUD_MINIMA_PASSWORD} caracteres")

            # Valida nombre y email creando una entidad temporal antes de calcular el hash costoso
            # "dummy" no es una contraseña: es un relleno, la entidad temporal nunca se guarda
            usuario_temp = Usuario(nombre=dto.nombre, email=dto.email, password_hash="dummy")  # noqa: S106

            if self.repo.encontrar_por_mail(usuario_temp.email) is not None:
                raise EmailYaRegistradoError(f"El email '{usuario_temp.email}' ya esta registrado")

            password_hash = self.hasher.hash(dto.password)
            usuario = Usuario(nombre=usuario_temp.nombre, email=usuario_temp.email, password_hash=password_hash)

            resultado = self.repo.guardar(usuario)
            if resultado is None:
                return None
            logger.info("Usuario registrado", extra={"evento": "usuario_creado", "id_usuario": resultado.idUsuario})

            return UsuarioDTO(
                idUsuario=id_persistido(resultado.idUsuario, "Usuario"),
                nombre=resultado.nombre,
                email=resultado.email,
            )
