from dataclasses import dataclass

from aplicacion.dtos.jugador_dto import JugadorDTO


@dataclass(frozen=True)
class ListadoJugadoresDTO:
    """El listado "Jugadores" de Gesdeportiva ya leido, venga del Excel o del PDF (US-206, US-210).

    Los primeros siete campos salen del titulo
    (`Jugadores - CLUB - CATEGORIA - CIUDAD - COMPETENCIA - TEMPORADA - ORGANIZADOR - AÑO`), tal cual el archivo
    los nombra: `categoria` y `competencia` no coinciden con los nombres de la app, solo sirven de sugerencia.
    `nombres` va en el orden del archivo, en formato `APELLIDOS, NOMBRES` y sin espacios de mas.
    """

    club: str
    categoria: str
    ciudad: str
    competencia: str
    temporada: str
    organizador: str
    anio: str
    nombres: tuple[str, ...]


@dataclass(frozen=True)
class FilaPlanillaDTO:
    """Una fila de la planilla de partido: un jugador o la fila `TOTALES` de su equipo (US-201).

    `nombre` va como en el archivo (`APELLIDOS, NOMBRES`, o `TOTALES`). `minutos` va sin redondear
    (`13:29` -> 13.4833...): la US-215 compara la suma contra `TOTALES` con tolerancia.

    Los cuatro ultimos (US-233) son None si el archivo no los trae, y siempre en la fila `TOTALES`.
    """

    nombre: str
    minutos: float
    puntos: int
    t2c: int
    t2l: int
    t3c: int
    t3l: int
    t1c: int
    t1l: int
    rebotesDef: int
    rebotesOf: int
    asistencias: int
    recuperos: int
    perdidas: int
    taponesRealizados: int
    taponesRecibidos: int
    faltasCometidas: int
    faltasRecibidas: int
    dorsal: str | None = None
    titular: bool | None = None
    valoracion: int | None = None
    masMenos: int | None = None


@dataclass(frozen=True)
class EquipoPlanillaDTO:
    """El bloque de un equipo en la planilla de partido: su club, sus jugadores y su fila `TOTALES` (US-201)."""

    club: str
    jugadores: tuple[FilaPlanillaDTO, ...]
    totales: FilaPlanillaDTO


@dataclass(frozen=True)
class PlanillaPartidoDTO:
    """La planilla de partido de Gesdeportiva ya leida, venga del Excel o del PDF (US-201, US-214).

    Los datos del titulo
    (`Estadísticas - LOCAL vs VISITANTE - CATEGORIA - CIUDAD - COMPETENCIA - TEMPORADA - ORGANIZADOR - AÑO`)
    van tal cual el archivo los nombra. La planilla no trae la fecha del partido.
    """

    local: EquipoPlanillaDTO
    visitante: EquipoPlanillaDTO
    categoria: str
    ciudad: str
    competencia: str
    temporada: str
    organizador: str
    anio: str


@dataclass(frozen=True)
class JugadorNuevoImportacionDTO:
    """Un jugador del listado que no existe en el club y se dara de alta al confirmar (US-212)."""

    indice: int
    nombre: str
    apellido: str

    @property
    def nombre_completo(self) -> str:
        """Nombre y apellido juntos, como se muestran en pantalla."""
        return f"{self.nombre} {self.apellido}"


@dataclass(frozen=True)
class JugadorExistenteImportacionDTO:
    """Un jugador del listado reconocido dentro del club (US-212)."""

    indice: int
    jugador: JugadorDTO
    ya_en_lista: bool
    requiere_revincular: bool


@dataclass(frozen=True)
class JugadorRepetidoImportacionDTO:
    """Un nombre que el archivo trae mas de una vez (F07): puede ser el mismo chico o dos con el mismo nombre.

    Si el usuario no dice nada, se carga una sola vez (la primera aparicion, `indice_primero`).
    """

    indice: int
    indice_primero: int
    nombre: str
    apellido: str

    @property
    def nombre_completo(self) -> str:
        """Nombre y apellido juntos, como se muestran en pantalla."""
        return f"{self.nombre} {self.apellido}"


@dataclass(frozen=True)
class CandidatoAmbiguoDTO:
    """Un candidato del club para resolver un nombre ambiguo del listado (US-212)."""

    jugador: JugadorDTO
    ya_en_lista: bool
    tiene_vinculo_vigente: bool


@dataclass(frozen=True)
class JugadorAmbiguoImportacionDTO:
    """Un nombre del listado que coincide con mas de un jugador del club (US-212)."""

    indice: int
    nombre_original: str
    nombre: str
    apellido: str
    candidatos: tuple[CandidatoAmbiguoDTO, ...]


@dataclass(frozen=True)
class PreviewImportacionListaDTO:
    """Resultado de `ImportarListaBuenaFeUseCase.preview()`, sin efectos en la base (US-212 AC1)."""

    nombre_club: str
    id_club: int | None
    id_competencia: int
    id_categoria: int
    creara_club: bool
    habilitara_categoria: bool
    creara_inscripcion: bool
    nuevos: tuple[JugadorNuevoImportacionDTO, ...]
    existentes: tuple[JugadorExistenteImportacionDTO, ...]
    ambiguos: tuple[JugadorAmbiguoImportacionDTO, ...]
    ausentes_en_archivo: tuple[JugadorDTO, ...]
    repetidos: tuple[JugadorRepetidoImportacionDTO, ...] = ()

    @property
    def tiene_ambiguos(self) -> bool:
        """Indica si el usuario tiene que resolver al menos un nombre ambiguo antes de confirmar."""
        return bool(self.ambiguos)


@dataclass(frozen=True)
class ResultadoImportacionListaDTO:
    """Resumen de lo que persistio `ImportarListaBuenaFeUseCase.confirmar()` (US-212).

    `ids_por_indice` tiene el `idJugador` de cada nombre del listado, en el orden del archivo (US-216).
    """

    id_club: int
    nombre_club: str
    id_inscripcion: int
    id_lista_buena_fe: int
    club_creado: bool
    categoria_habilitada: bool
    inscripcion_creada: bool
    jugadores_creados: tuple[JugadorDTO, ...]
    jugadores_revinculados: tuple[JugadorDTO, ...]
    jugadores_agregados_a_lista: tuple[JugadorDTO, ...]
    jugadores_ya_en_lista: tuple[JugadorDTO, ...]
    ausentes_en_archivo: tuple[JugadorDTO, ...]
    ids_por_indice: tuple[int, ...] = ()


@dataclass(frozen=True)
class Diferencia:
    """Una columna de un equipo donde la suma de los jugadores no da lo que dice `TOTALES` (US-215).

    `columna` es el nombre del campo en `FilaPlanillaDTO`, p. ej. `puntos` o `t2c`.
    """

    equipo: str
    columna: str
    suma: float
    total: float


@dataclass(frozen=True)
class PreviewImportacionPartidoDTO:
    """Resultado de `ImportarPlanillaPartidoUseCase.preview()`, sin efectos en la base (US-216 AC1).

    `local` y `visitante` son las vistas previas de las listas de buena fe de cada club (que se crearia y que
    jugadores son nuevos, existentes o ambiguos), ya con la inversion aplicada si se pidio. `ya_cargado` solo
    puede ser verdadero si se paso la fecha y los dos clubes existen.
    """

    local: PreviewImportacionListaDTO
    visitante: PreviewImportacionListaDTO
    diferencias: tuple[Diferencia, ...]
    ya_cargado: bool


@dataclass(frozen=True)
class IngestReportDTO:
    """Resumen de lo que guardo `ImportarPlanillaPartidoUseCase.confirmar()` (US-216 AC5).

    Una planilla se importa entera o no se importa: si se rechaza, `confirmar()` lanza el error con la causa y no
    hay reporte. Los rechazados de una tanda los junta la pantalla de la US-207.
    """

    id_partido: int
    local: ResultadoImportacionListaDTO
    visitante: ResultadoImportacionListaDTO
    ambiguos_resueltos: int

    @property
    def jugadores_procesados(self) -> int:
        """Filas de jugadores de los dos equipos."""
        return len(self.local.ids_por_indice) + len(self.visitante.ids_por_indice)

    @property
    def jugadores_creados(self) -> int:
        """Jugadores dados de alta en los dos clubes."""
        return len(self.local.jugadores_creados) + len(self.visitante.jugadores_creados)

    @property
    def jugadores_existentes(self) -> int:
        """Filas que se reconocieron como jugadores que el club ya tenia."""
        return self.jugadores_procesados - self.jugadores_creados
