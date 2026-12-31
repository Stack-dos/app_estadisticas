import logging

from aplicacion.dtos.competencia_dto import InscribirClubDTO, InscripcionDTO
from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.entidades.competencia import Inscripcion
from dominio.exceptions import (
    CategoriaNoEncontradaError,
    CategoriaNoHabilitadaError,
    ClubNoEncontradoError,
    CompetenciaNoEncontradaError,
    DatoInvalidoError,
    InscripcionDuplicadaError,
)
from dominio.repositorios.club_repositorio import ClubRepositorio
from dominio.repositorios.competencia_repositorio import CompetenciaRepositorio
from utils import fecha_iso, id_persistido

# logging de la biblioteca estandar: el correlation_id lo agrega el handler (US-110).
logger = logging.getLogger(__name__)


class InscribirClubEnCompetenciaUseCase:
    def __init__(
        self, repo_competencia: CompetenciaRepositorio, repo_club: ClubRepositorio, unidad_de_trabajo: UnidadDeTrabajo
    ):
        """
        Funcion que permite inicializar el caso de uso de inscribir un club en una competencia
        Args:
            repo_competencia (CompetenciaRepositorio): Repositorio de competencias, categorias e inscripciones
            repo_club (ClubRepositorio): Repositorio de clubes, para verificar que el club exista
            unidad_de_trabajo (UnidadDeTrabajo): Transaccion de las escrituras (F08).
        """
        self.repo_competencia = repo_competencia
        self.repo_club = repo_club
        self._unidad_de_trabajo = unidad_de_trabajo

    def ejecutar(self, dto: InscribirClubDTO) -> InscripcionDTO | None:
        """
        Funcion que permite inscribir un club en una competencia, generando automaticamente su lista de
        buena fe vacia. Ambas cosas se guardan de forma atomica (o se guardan las dos, o ninguna).

        Args:
            dto (InscribirClubDTO): DTO con el club, la categoria, la competencia y la fecha de presentacion

        Raises:
            DatoInvalidoError: Si falta la fecha de presentacion o no es una fecha AAAA-MM-DD.
            ClubNoEncontradoError: Si el club no existe.
            CompetenciaNoEncontradaError: Si la competencia no existe.
            CategoriaNoEncontradaError: Si la categoria no existe.
            CategoriaNoHabilitadaError: Si la categoria no esta habilitada en la competencia.
            InscripcionDuplicadaError: Si el club ya esta inscripto en esa competencia y categoria.

        Returns:
            InscripcionDTO | None: DTO con la inscripcion y el id de su lista de buena fe, o None si no se pudo guardar
        """
        fecha = fecha_iso(dto.fechaPresentacion)
        if fecha is None:
            raise DatoInvalidoError("Ingresá una fecha de presentación")

        with self._unidad_de_trabajo.transaccion():
            if self.repo_club.buscar_por_id(dto.idClub) is None:
                raise ClubNoEncontradoError(f"No existe un club con idClub={dto.idClub}")

            if self.repo_competencia.buscar_competencia_por_id(dto.idCompetencia) is None:
                raise CompetenciaNoEncontradaError(f"No existe una competencia con idCompetencia={dto.idCompetencia}")

            categorias = self.repo_competencia.obtener_categorias()
            if not any(c.idCategoria == dto.idCategoria for c in categorias):
                raise CategoriaNoEncontradaError(f"No existe una categoria con idCategoria={dto.idCategoria}")

            habilitadas = self.repo_competencia.obtener_categorias_de_competencia(dto.idCompetencia)
            if not any(c.idCategoria == dto.idCategoria for c in habilitadas):
                raise CategoriaNoHabilitadaError(
                    f"La categoria (idCategoria={dto.idCategoria}) no esta habilitada en la competencia "
                    f"(idCompetencia={dto.idCompetencia})"
                )

            # La tabla inscripcion no tiene UNIQUE(club, categoria, competencia): la regla se valida acá.
            inscripciones = self.repo_competencia.obtener_inscripciones_por_club(dto.idClub)
            if any(i.idCompetencia == dto.idCompetencia and i.idCategoria == dto.idCategoria for i in inscripciones):
                raise InscripcionDuplicadaError(
                    f"El club (idClub={dto.idClub}) ya esta inscripto en la competencia "
                    f"(idCompetencia={dto.idCompetencia}) y categoria (idCategoria={dto.idCategoria})"
                )

            inscripcion = Inscripcion(idClub=dto.idClub, idCategoria=dto.idCategoria, idCompetencia=dto.idCompetencia)
            resultado = self.repo_competencia.inscribir_con_lista(inscripcion, fecha)
            if resultado is None:
                return None

            inscripcion_guardada, lista_buena_fe = resultado
            logger.info(
                "Club inscripto",
                extra={"evento": "inscripcion_creada", "id_inscripcion": inscripcion_guardada.idInscripcion},
            )
            return InscripcionDTO(
                idInscripcion=id_persistido(inscripcion_guardada.idInscripcion, "Inscripcion"),
                idClub=inscripcion_guardada.idClub,
                idCategoria=inscripcion_guardada.idCategoria,
                idCompetencia=inscripcion_guardada.idCompetencia,
                idListaBuenaFe=id_persistido(lista_buena_fe.idListaBuenaFe, "ListaBuenaFe"),
            )
