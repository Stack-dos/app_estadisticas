"""Caso de uso para importar una lista de buena fe desde un listado de la CAB (US-212).

Tiene dos pasos bien separados:
- `preview()`: analiza el `ListadoJugadoresDTO` contra la base sin guardar nada (AC1).
- `confirmar()`: valida que todos los ambiguos tengan eleccion (AC2) y recién ahi persiste lo que falta
  (club sin vinculo con el usuario, habilitacion de categoria, inscripcion con lista, jugadores nuevos,
  revinculaciones y altas en la lista). Los jugadores que ya estaban en la lista y no vienen en el archivo
  no se quitan: se informan.
"""

import logging
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from datetime import date

from aplicacion.casos_uso.agregar_jugador_lista import AgregarJugadorAListaBuenaFeUseCase
from aplicacion.casos_uso.crear_club import CrearClubUseCase
from aplicacion.casos_uso.habilitar_categoria_competencia import HabilitarCategoriaEnCompetenciaUseCase
from aplicacion.casos_uso.inscribir_club_competencia import InscribirClubEnCompetenciaUseCase
from aplicacion.casos_uso.registrar_jugador import RegistrarJugadorUseCase
from aplicacion.casos_uso.vincular_jugador_club import VincularJugadorAClubUseCase
from aplicacion.dtos.club_dto import CrearClubDTO, VincularJugadorClubDTO
from aplicacion.dtos.competencia_dto import CategoriaCompetenciaDTO, InscribirClubDTO
from aplicacion.dtos.ingest_dto import (
    CandidatoAmbiguoDTO,
    JugadorAmbiguoImportacionDTO,
    JugadorExistenteImportacionDTO,
    JugadorNuevoImportacionDTO,
    JugadorRepetidoImportacionDTO,
    ListadoJugadoresDTO,
    PreviewImportacionListaDTO,
    ResultadoImportacionListaDTO,
)
from aplicacion.dtos.jugador_dto import CrearJugadorDTO, JugadorDTO
from aplicacion.dtos.lista_buena_fe_dto import AgregarJugadorListaDTO
from aplicacion.servicios.identificador_jugadores import (
    Ambiguo,
    Existente,
    IdentificadorJugadores,
    Nuevo,
    clave_nombre,
    clave_texto,
    separar_nombre,
)
from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.entidades.club import Club
from dominio.entidades.competencia import Inscripcion, ListaBuenaFe
from dominio.entidades.jugador import Jugador
from dominio.exceptions import (
    CategoriaNoEncontradaError,
    ClubNoEncontradoError,
    CompetenciaNoEncontradaError,
    DatoInvalidoError,
    ListaBuenaFeNoEncontradaError,
    VinculoSuperpuestoError,
)
from dominio.repositorios.club_repositorio import ClubRepositorio
from dominio.repositorios.competencia_repositorio import CompetenciaRepositorio
from dominio.repositorios.jugador_repositorio import JugadorRepositorio
from utils import fecha_iso, id_persistido

# logging de la biblioteca estandar: el correlation_id lo agrega el handler (US-110).
logger = logging.getLogger(__name__)


def _a_jugador_dto(jugador: Jugador) -> JugadorDTO:
    """Convierte una entidad `Jugador` persistida en `JugadorDTO`."""
    return JugadorDTO(
        nombre_completo=jugador.nombre_completo,
        id=id_persistido(jugador.idJugador, "Jugador"),
        anioNacimiento=jugador.anioNacimiento,
        nombre=jugador.nombre,
        apellido=jugador.apellido,
    )


def _ordenar_jugadores(jugadores: list[JugadorDTO]) -> tuple[JugadorDTO, ...]:
    """Ordena una lista de jugadores por apellido y nombre (sin tildes ni mayusculas)."""
    return tuple(sorted(jugadores, key=lambda j: (clave_texto(j.apellido), clave_texto(j.nombre), j.id)))


@dataclass(frozen=True)
class _AnalisisImportacion:
    """Estado interno calculado en solo lectura y compartido por `preview()` y `confirmar()`."""

    preview: PreviewImportacionListaDTO
    club_existente: Club | None
    inscripcion_existente: Inscripcion | None
    lista_existente: ListaBuenaFe | None
    jugadores_previos_en_lista: dict[int, JugadorDTO]


class ImportarListaBuenaFeUseCase:
    """Importa el listado de jugadores de la CAB en una lista de buena fe (US-212)."""

    def __init__(
        self,
        repo_club: ClubRepositorio,
        repo_competencia: CompetenciaRepositorio,
        repo_jugador: JugadorRepositorio,
        unidad_de_trabajo: UnidadDeTrabajo,
        identificador: IdentificadorJugadores | None = None,
    ) -> None:
        """
        Inicializa el caso de uso con los repositorios necesarios.

        Args:
            repo_club (ClubRepositorio): Repositorio de clubes.
            repo_competencia (CompetenciaRepositorio): Repositorio de competencias, categorias e inscripciones.
            repo_jugador (JugadorRepositorio): Repositorio de jugadores y vinculos.
            unidad_de_trabajo (UnidadDeTrabajo): Agrupa las escrituras de `confirmar` en una transaccion (F08).
            identificador (IdentificadorJugadores | None): Servicio de identificacion por nombre (US-211).
                Si no se pasa, se construye con `repo_jugador`.
        """
        self.repo_club = repo_club
        self.repo_competencia = repo_competencia
        self.repo_jugador = repo_jugador
        self._unidad_de_trabajo = unidad_de_trabajo
        self.identificador = identificador or IdentificadorJugadores(repo_jugador)

        self._crear_club = CrearClubUseCase(repo_club, unidad_de_trabajo=unidad_de_trabajo)
        self._habilitar_categoria = HabilitarCategoriaEnCompetenciaUseCase(
            repo_competencia, unidad_de_trabajo=unidad_de_trabajo
        )
        self._inscribir_club = InscribirClubEnCompetenciaUseCase(
            repo_competencia, repo_club, unidad_de_trabajo=unidad_de_trabajo
        )
        self._registrar_jugador = RegistrarJugadorUseCase(repo_jugador, unidad_de_trabajo=unidad_de_trabajo)
        self._vincular_jugador = VincularJugadorAClubUseCase(
            repo_jugador, repo_club, unidad_de_trabajo=unidad_de_trabajo
        )
        self._agregar_a_lista = AgregarJugadorAListaBuenaFeUseCase(
            repo_competencia, repo_jugador, unidad_de_trabajo=unidad_de_trabajo
        )

    def preview(
        self,
        listado: ListadoJugadoresDTO,
        id_competencia: int,
        id_categoria: int,
        id_club: int | None = None,
    ) -> PreviewImportacionListaDTO:
        """
        Simula la importacion y devuelve que jugadores son nuevos, existentes o ambiguos, y que se crearia.

        No persiste nada en la base de datos (AC1).

        Args:
            listado (ListadoJugadoresDTO): Listado ya leido del Excel o PDF (US-206 / US-210).
            id_competencia (int): Competencia elegida por el usuario.
            id_categoria (int): Categoria elegida por el usuario.
            id_club (int | None): Club elegido explicitamente. Si es `None`, se busca o sugiere `listado.club`.

        Raises:
            CompetenciaNoEncontradaError: Si la competencia no existe.
            CategoriaNoEncontradaError: Si la categoria no existe.
            ClubNoEncontradoError: Si se paso `id_club` y ese club no existe.
            DatoInvalidoError: Si el nombre del club esta vacio o algun nombre no tiene formato `APELLIDOS, NOMBRES`.

        Returns:
            PreviewImportacionListaDTO: Vista previa completa, lista para mostrar en pantalla.
        """
        return self._analizar(listado, id_competencia, id_categoria, id_club).preview

    def confirmar(
        self,
        listado: ListadoJugadoresDTO,
        id_competencia: int,
        id_categoria: int,
        resoluciones_ambiguos: Mapping[int, int | None] | None = None,
        id_club: int | None = None,
        fecha_presentacion: str | None = None,
        repetidos_son_otros: Collection[int] = (),
    ) -> ResultadoImportacionListaDTO:
        """
        Ejecuta la importacion del listado en la lista de buena fe.

        Valida todo antes de escribir en la base: si falta resolver algun ambiguo (AC2) o hay un dato invalido,
        lanza un `ErrorDeDominio` y no persiste nada. Todas las escrituras van en una sola transaccion (F08): si
        una falla a la mitad, no queda nada guardado (ni el club, ni la inscripcion, ni jugadores sueltos).

        Args:
            listado (ListadoJugadoresDTO): Listado ya leido del Excel o PDF.
            id_competencia (int): Competencia elegida por el usuario.
            id_categoria (int): Categoria elegida por el usuario.
            resoluciones_ambiguos (Mapping[int, int | None] | None): Mapa `ambiguo.indice -> idJugador | None`
                (`None` significa "es otro jugador, darlo de alta"). Obligatorio si hay ambiguos.
            id_club (int | None): Club elegido explicitamente. Si es `None`, usa `listado.club` (y lo crea sin
                vinculo con el usuario si no existe).
            fecha_presentacion (str | None): Fecha `AAAA-MM-DD` usada para la inscripcion y los vinculos nuevos.
                Si es `None`, usa la fecha de hoy.
            repetidos_son_otros (Collection[int]): Indices de `preview.repetidos` que son otro chico con el mismo
                nombre: se dan de alta. Los demas repetidos se cargan una sola vez (F07).

        Raises:
            CompetenciaNoEncontradaError: Si la competencia no existe.
            CategoriaNoEncontradaError: Si la categoria no existe.
            ClubNoEncontradoError: Si se paso `id_club` y ese club no existe.
            DatoInvalidoError: Si faltan resolver ambiguos, una eleccion no corresponde a sus candidatos,
                la fecha es invalida o algun nombre esta mal formado.
            VinculoSuperpuestoError: Si un jugador existente a revincular tiene un vinculo previo posterior
                o iniciado el mismo dia que `fecha_presentacion`.

        Returns:
            ResultadoImportacionListaDTO: Resumen de todo lo creado, revinculado, agregado e informado.
        """
        with self._unidad_de_trabajo.transaccion():
            return self._confirmar(
                listado,
                id_competencia,
                id_categoria,
                resoluciones_ambiguos,
                id_club,
                fecha_presentacion,
                repetidos_son_otros,
            )

    def _confirmar(
        self,
        listado: ListadoJugadoresDTO,
        id_competencia: int,
        id_categoria: int,
        resoluciones_ambiguos: Mapping[int, int | None] | None = None,
        id_club: int | None = None,
        fecha_presentacion: str | None = None,
        repetidos_son_otros: Collection[int] = (),
    ) -> ResultadoImportacionListaDTO:
        """Hace la importacion de `confirmar`, que la envuelve en la transaccion."""
        # Sin fecha de presentacion se usa la de hoy
        fecha = date.today().isoformat() if fecha_presentacion is None else fecha_iso(fecha_presentacion)
        if fecha is None:
            raise DatoInvalidoError(f"La fecha '{fecha_presentacion}' no es valida (esperado AAAA-MM-DD).")
        analisis = self._analizar(listado, id_competencia, id_categoria, id_club)
        preview = analisis.preview

        elecciones = self._validar_resoluciones(preview.ambiguos, resoluciones_ambiguos)
        repetidos_por_indice = {r.indice: r for r in preview.repetidos}
        if desconocidos := set(repetidos_son_otros) - repetidos_por_indice.keys():
            raise DatoInvalidoError(f"Las filas {sorted(desconocidos)} no son nombres repetidos en el archivo.")

        # Pre-validamos las revinculaciones antes de escribir nada, para no dejar cambios a medias.
        if preview.id_club is not None:
            self._validar_revinculaciones(preview, elecciones, preview.id_club, fecha)

        # 1. Club (si no existe, se crea sin vinculo con el usuario: idUsuario=None).
        club_creado = False
        if analisis.club_existente is None:
            club_dto = self._crear_club.ejecutar(CrearClubDTO(nombre=preview.nombre_club), idUsuario=None)
            if club_dto is None:
                raise RuntimeError(f"No se pudo crear el club '{preview.nombre_club}'.")
            id_club_final = club_dto.idClub
            nombre_club_final = club_dto.nombre
            club_creado = True
        else:
            id_club_final = id_persistido(analisis.club_existente.idClub, "Club")
            nombre_club_final = analisis.club_existente.nombre

        # 2. Habilitacion de categoria en la competencia.
        categoria_habilitada = False
        if preview.habilitara_categoria:
            habilitada = self._habilitar_categoria.ejecutar(
                CategoriaCompetenciaDTO(idCompetencia=id_competencia, idCategoria=id_categoria)
            )
            if habilitada is None:
                raise RuntimeError(
                    f"No se pudo habilitar la categoria {id_categoria} en la competencia {id_competencia}."
                )
            categoria_habilitada = True

        # 3. Inscripcion y su lista de buena fe (1:1).
        inscripcion_creada = False
        if analisis.inscripcion_existente is None:
            inscripcion_dto = self._inscribir_club.ejecutar(
                InscribirClubDTO(
                    idClub=id_club_final,
                    idCategoria=id_categoria,
                    idCompetencia=id_competencia,
                    fechaPresentacion=fecha,
                )
            )
            if inscripcion_dto is None:
                raise RuntimeError(f"No se pudo inscribir el club {id_club_final} en la competencia {id_competencia}.")
            id_inscripcion = inscripcion_dto.idInscripcion
            id_lista = inscripcion_dto.idListaBuenaFe
            inscripcion_creada = True
        else:
            id_inscripcion = id_persistido(analisis.inscripcion_existente.idInscripcion, "Inscripcion")
            if analisis.lista_existente is None:
                raise ListaBuenaFeNoEncontradaError(
                    f"La inscripcion (idInscripcion={id_inscripcion}) no tiene lista de buena fe"
                )
            id_lista = id_persistido(analisis.lista_existente.idListaBuenaFe, "ListaBuenaFe")

        # 4. Jugadores: nuevos, existentes y ambiguos resueltos.
        en_lista_ids = set(analisis.jugadores_previos_en_lista.keys())
        creados: list[JugadorDTO] = []
        revinculados: list[JugadorDTO] = []
        agregados_a_lista: list[JugadorDTO] = []
        ya_en_lista: list[JugadorDTO] = []
        revinculados_ids: set[int] = set()
        ya_en_lista_reportados_ids: set[int] = set()
        presentes_en_archivo_ids: set[int] = set()

        def _dar_de_alta_y_agregar(nombre: str, apellido: str) -> int:
            creado = self._registrar_jugador.ejecutar(
                CrearJugadorDTO(nombre=nombre, apellido=apellido, anioNacimiento=None)
            )
            if creado is None:
                raise RuntimeError(f"No se pudo registrar al jugador '{nombre} {apellido}'.")
            vinculo = self._vincular_jugador.ejecutar(
                VincularJugadorClubDTO(idJugador=creado.id, idClub=id_club_final, fechaDesde=fecha)
            )
            if vinculo is None:
                raise RuntimeError(f"No se pudo vincular al jugador {creado.id} con el club {id_club_final}.")
            agregado = self._agregar_a_lista.ejecutar(
                AgregarJugadorListaDTO(idInscripcion=id_inscripcion, idJugador=creado.id)
            )
            if agregado is None:
                raise RuntimeError(f"No se pudo agregar al jugador {creado.id} a la lista {id_lista}.")
            creados.append(creado)
            agregados_a_lista.append(creado)
            en_lista_ids.add(creado.id)
            presentes_en_archivo_ids.add(creado.id)
            return creado.id

        def _procesar_existente(jugador_dto: JugadorDTO, requiere_revincular: bool) -> None:
            presentes_en_archivo_ids.add(jugador_dto.id)
            if requiere_revincular and jugador_dto.id not in revinculados_ids:
                vinculo = self._vincular_jugador.ejecutar(
                    VincularJugadorClubDTO(idJugador=jugador_dto.id, idClub=id_club_final, fechaDesde=fecha)
                )
                if vinculo is None:
                    raise RuntimeError(
                        f"No se pudo revincular al jugador {jugador_dto.id} con el club {id_club_final}."
                    )
                revinculados_ids.add(jugador_dto.id)
                revinculados.append(jugador_dto)

            if jugador_dto.id in en_lista_ids:
                if (
                    jugador_dto.id in analisis.jugadores_previos_en_lista
                    and jugador_dto.id not in ya_en_lista_reportados_ids
                ):
                    ya_en_lista_reportados_ids.add(jugador_dto.id)
                    ya_en_lista.append(jugador_dto)
                return

            agregado = self._agregar_a_lista.ejecutar(
                AgregarJugadorListaDTO(idInscripcion=id_inscripcion, idJugador=jugador_dto.id)
            )
            if agregado is None:
                raise RuntimeError(f"No se pudo agregar al jugador {jugador_dto.id} a la lista {id_lista}.")
            en_lista_ids.add(jugador_dto.id)
            agregados_a_lista.append(jugador_dto)

        # Procesamos en el orden original del archivo (nuevos, existentes y ambiguos).
        nuevos_por_indice = {n.indice: n for n in preview.nuevos}
        existentes_por_indice = {e.indice: e for e in preview.existentes}
        ambiguos_por_indice = {a.indice: a for a in preview.ambiguos}
        # El jugador de cada fila del archivo: la US-216 lo usa para armar el boxscore del partido.
        id_por_indice: dict[int, int] = {}

        for indice in range(len(listado.nombres)):
            if indice in nuevos_por_indice:
                nuevo = nuevos_por_indice[indice]
                id_por_indice[indice] = _dar_de_alta_y_agregar(nuevo.nombre, nuevo.apellido)
            elif indice in existentes_por_indice:
                existente = existentes_por_indice[indice]
                _procesar_existente(existente.jugador, existente.requiere_revincular)
                id_por_indice[indice] = existente.jugador.id
            elif indice in ambiguos_por_indice:
                ambiguo = ambiguos_por_indice[indice]
                eleccion = elecciones[indice]
                if eleccion is None:
                    id_por_indice[indice] = _dar_de_alta_y_agregar(ambiguo.nombre, ambiguo.apellido)
                else:
                    candidato = next(c for c in ambiguo.candidatos if c.jugador.id == eleccion)
                    _procesar_existente(candidato.jugador, requiere_revincular=not candidato.tiene_vinculo_vigente)
                    id_por_indice[indice] = eleccion
            elif indice in repetidos_son_otros:
                repetido = repetidos_por_indice[indice]
                id_por_indice[indice] = _dar_de_alta_y_agregar(repetido.nombre, repetido.apellido)
            else:
                # Repetido que es el mismo chico: se cargo una sola vez, en su primera aparicion (F07).
                id_por_indice[indice] = id_por_indice[repetidos_por_indice[indice].indice_primero]

        ausentes = _ordenar_jugadores(
            [
                jugador_dto
                for id_jugador, jugador_dto in analisis.jugadores_previos_en_lista.items()
                if id_jugador not in presentes_en_archivo_ids
            ]
        )

        logger.info(
            "Lista de buena fe importada",
            extra={
                "evento": "lista_buena_fe_importada",
                "id_club": id_club_final,
                "id_inscripcion": id_inscripcion,
                "jugadores_creados": len(creados),
                "jugadores_agregados": len(agregados_a_lista),
                "jugadores_ya_en_lista": len(ya_en_lista),
                "ausentes_en_archivo": len(ausentes),
            },
        )

        return ResultadoImportacionListaDTO(
            id_club=id_club_final,
            nombre_club=nombre_club_final,
            id_inscripcion=id_inscripcion,
            id_lista_buena_fe=id_lista,
            club_creado=club_creado,
            categoria_habilitada=categoria_habilitada,
            inscripcion_creada=inscripcion_creada,
            jugadores_creados=tuple(creados),
            jugadores_revinculados=tuple(revinculados),
            jugadores_agregados_a_lista=tuple(agregados_a_lista),
            jugadores_ya_en_lista=tuple(ya_en_lista),
            ausentes_en_archivo=ausentes,
            ids_por_indice=tuple(id_por_indice[i] for i in range(len(listado.nombres))),
        )

    def _analizar(
        self,
        listado: ListadoJugadoresDTO,
        id_competencia: int,
        id_categoria: int,
        id_club: int | None,
    ) -> _AnalisisImportacion:
        """Ejecuta todas las lecturas y clasificaciones sin modificar la base."""
        if self.repo_competencia.buscar_competencia_por_id(id_competencia) is None:
            raise CompetenciaNoEncontradaError(f"No existe una competencia con idCompetencia={id_competencia}")

        if not any(c.idCategoria == id_categoria for c in self.repo_competencia.obtener_categorias()):
            raise CategoriaNoEncontradaError(f"No existe una categoria con idCategoria={id_categoria}")

        habilitadas = self.repo_competencia.obtener_categorias_de_competencia(id_competencia)
        habilitara_categoria = not any(c.idCategoria == id_categoria for c in habilitadas)

        club_existente, nombre_club = self._resolver_club(listado, id_club)
        id_club_existente = id_persistido(club_existente.idClub, "Club") if club_existente is not None else None

        inscripcion_existente: Inscripcion | None = None
        lista_existente: ListaBuenaFe | None = None
        jugadores_previos_en_lista: dict[int, JugadorDTO] = {}

        if id_club_existente is not None:
            inscripciones = self.repo_competencia.obtener_inscripciones_por_club(id_club_existente)
            inscripcion_existente = next(
                (i for i in inscripciones if i.idCompetencia == id_competencia and i.idCategoria == id_categoria),
                None,
            )
            if inscripcion_existente is not None:
                id_insc = id_persistido(inscripcion_existente.idInscripcion, "Inscripcion")
                lista_existente = self.repo_competencia.obtener_lista_por_inscripcion(id_insc)
                if lista_existente is not None:
                    id_lista = id_persistido(lista_existente.idListaBuenaFe, "ListaBuenaFe")
                    for fila in self.repo_competencia.obtener_jugadores_lista(id_lista):
                        jugador = self.repo_jugador.buscar_por_id(fila.idJugador)
                        if jugador is not None:
                            dto = _a_jugador_dto(jugador)
                            jugadores_previos_en_lista[dto.id] = dto

        nuevos: list[JugadorNuevoImportacionDTO] = []
        existentes: list[JugadorExistenteImportacionDTO] = []
        ambiguos: list[JugadorAmbiguoImportacionDTO] = []
        repetidos: list[JugadorRepetidoImportacionDTO] = []
        # Primera aparicion de cada nombre nuevo y de cada jugador existente: las siguientes son "repetidos"
        claves_nuevos_vistas: dict[str, int] = {}
        ids_existentes_vistos: dict[int, int] = {}
        ids_posibles_en_archivo: set[int] = set()

        if id_club_existente is None:
            # El club todavia no existe: todos los nombres son nuevos (validamos el formato igual).
            for indice, nombre_original in enumerate(listado.nombres):
                nombre, apellido = separar_nombre(nombre_original)
                clave = clave_nombre(nombre, apellido)
                if clave in claves_nuevos_vistas:
                    repetidos.append(
                        JugadorRepetidoImportacionDTO(indice, claves_nuevos_vistas[clave], nombre, apellido)
                    )
                    continue
                claves_nuevos_vistas[clave] = indice
                nuevos.append(JugadorNuevoImportacionDTO(indice=indice, nombre=nombre, apellido=apellido))
        else:
            vigentes_ids = {
                id_persistido(j.idJugador, "Jugador")
                for j in (self.repo_jugador.buscar_por_club(id_club_existente) or [])
            }
            identificaciones = self.identificador.identificar(listado.nombres, id_club_existente)
            for indice, (nombre_original, ident) in enumerate(zip(listado.nombres, identificaciones, strict=True)):
                if isinstance(ident, Nuevo):
                    clave = clave_nombre(ident.nombre, ident.apellido)
                    if clave in claves_nuevos_vistas:
                        repetidos.append(
                            JugadorRepetidoImportacionDTO(
                                indice, claves_nuevos_vistas[clave], ident.nombre, ident.apellido
                            )
                        )
                        continue
                    claves_nuevos_vistas[clave] = indice
                    nuevos.append(
                        JugadorNuevoImportacionDTO(indice=indice, nombre=ident.nombre, apellido=ident.apellido)
                    )
                elif isinstance(ident, Existente):
                    dto = _a_jugador_dto(ident.jugador)
                    ids_posibles_en_archivo.add(dto.id)
                    if dto.id in ids_existentes_vistos:
                        repetidos.append(
                            JugadorRepetidoImportacionDTO(
                                indice, ids_existentes_vistos[dto.id], ident.jugador.nombre, ident.jugador.apellido
                            )
                        )
                        continue
                    ids_existentes_vistos[dto.id] = indice
                    existentes.append(
                        JugadorExistenteImportacionDTO(
                            indice=indice,
                            jugador=dto,
                            ya_en_lista=dto.id in jugadores_previos_en_lista,
                            requiere_revincular=dto.id not in vigentes_ids,
                        )
                    )
                elif isinstance(ident, Ambiguo):
                    candidatos_dto = tuple(
                        CandidatoAmbiguoDTO(
                            jugador=_a_jugador_dto(c),
                            ya_en_lista=id_persistido(c.idJugador, "Jugador") in jugadores_previos_en_lista,
                            tiene_vinculo_vigente=id_persistido(c.idJugador, "Jugador") in vigentes_ids,
                        )
                        for c in ident.candidatos
                    )
                    for cand in candidatos_dto:
                        ids_posibles_en_archivo.add(cand.jugador.id)
                    ambiguos.append(
                        JugadorAmbiguoImportacionDTO(
                            indice=indice,
                            nombre_original=nombre_original,
                            nombre=ident.nombre,
                            apellido=ident.apellido,
                            candidatos=candidatos_dto,
                        )
                    )

        ausentes = _ordenar_jugadores(
            [
                jugador_dto
                for id_jugador, jugador_dto in jugadores_previos_en_lista.items()
                if id_jugador not in ids_posibles_en_archivo
            ]
        )

        preview = PreviewImportacionListaDTO(
            nombre_club=nombre_club,
            id_club=id_club_existente,
            id_competencia=id_competencia,
            id_categoria=id_categoria,
            creara_club=club_existente is None,
            habilitara_categoria=habilitara_categoria,
            creara_inscripcion=inscripcion_existente is None,
            nuevos=tuple(nuevos),
            existentes=tuple(existentes),
            ambiguos=tuple(ambiguos),
            ausentes_en_archivo=ausentes,
            repetidos=tuple(repetidos),
        )

        return _AnalisisImportacion(
            preview=preview,
            club_existente=club_existente,
            inscripcion_existente=inscripcion_existente,
            lista_existente=lista_existente,
            jugadores_previos_en_lista=jugadores_previos_en_lista,
        )

    def _resolver_club(self, listado: ListadoJugadoresDTO, id_club: int | None) -> tuple[Club | None, str]:
        """Resuelve el club por ID explicito o por el nombre sugerido del titulo del listado."""
        if id_club is not None:
            club = self.repo_club.buscar_por_id(id_club)
            if club is None:
                raise ClubNoEncontradoError(f"No existe un club con idClub={id_club}")
            return club, club.nombre

        nombre_sugerido = " ".join(listado.club.split())
        if not nombre_sugerido:
            raise DatoInvalidoError("El nombre del club en el listado no puede estar vacio.")

        clubes = self.repo_club.listar_todos()
        # Primero coincidencia exacta sin distinguir mayusculas (como CrearClubUseCase);
        # si no hay, probamos sin tildes ni espacios de mas (los titulos de la CAB suelen venir en mayusculas).
        for club in clubes:
            if club.nombre.casefold() == nombre_sugerido.casefold():
                return club, club.nombre
        clave_buscada = clave_texto(nombre_sugerido)
        for club in clubes:
            if clave_texto(club.nombre) == clave_buscada:
                return club, club.nombre
        return None, nombre_sugerido

    def _validar_resoluciones(
        self,
        ambiguos: tuple[JugadorAmbiguoImportacionDTO, ...],
        resoluciones: Mapping[int, int | None] | None,
    ) -> dict[int, int | None]:
        """Exige una eleccion valida para cada jugador ambiguo antes de confirmar (AC2)."""
        if not ambiguos:
            return {}
        mapa = dict(resoluciones) if resoluciones is not None else {}
        faltantes = [amb for amb in ambiguos if amb.indice not in mapa]
        if faltantes:
            nombres = ", ".join(amb.nombre_original for amb in faltantes)
            raise DatoInvalidoError(
                f"Hay {len(faltantes)} jugador(es) ambiguo(s) sin resolver ({nombres}). "
                "Elegí a quién corresponde cada uno o indicá que es otro jugador antes de confirmar."
            )

        validadas: dict[int, int | None] = {}
        for amb in ambiguos:
            eleccion = mapa[amb.indice]
            if eleccion is not None:
                ids_validos = {c.jugador.id for c in amb.candidatos}
                if eleccion not in ids_validos:
                    raise DatoInvalidoError(
                        f"La elección (idJugador={eleccion}) no corresponde a ningún candidato de "
                        f"'{amb.nombre_original}'."
                    )
            validadas[amb.indice] = eleccion
        return validadas

    def _validar_revinculaciones(
        self,
        preview: PreviewImportacionListaDTO,
        elecciones: dict[int, int | None],
        id_club: int,
        fecha_desde: str,
    ) -> None:
        """Verifica las fechas de revinculacion antes de persistir nada, replicando VincularJugadorAClubUseCase."""
        ids_a_revincular: set[int] = {e.jugador.id for e in preview.existentes if e.requiere_revincular}
        for amb in preview.ambiguos:
            eleccion = elecciones[amb.indice]
            if eleccion is None:
                continue
            candidato = next(c for c in amb.candidatos if c.jugador.id == eleccion)
            if not candidato.tiene_vinculo_vigente:
                ids_a_revincular.add(eleccion)

        for id_jugador in ids_a_revincular:
            for anterior in self.repo_jugador.historial_vinculos(id_jugador):
                if anterior.fechaHasta is not None and fecha_desde < anterior.fechaHasta:
                    raise VinculoSuperpuestoError(
                        f"El vinculo nuevo empieza el {fecha_desde}, antes de que termine el anterior del jugador "
                        f"(idClub={anterior.idClub}, hasta {anterior.fechaHasta})"
                    )
                if anterior.idClub == id_club and anterior.fechaDesde == fecha_desde:
                    raise VinculoSuperpuestoError(
                        f"El jugador ya tuvo un vinculo con este club iniciado el {fecha_desde}; "
                        "elegí una fecha posterior"
                    )
