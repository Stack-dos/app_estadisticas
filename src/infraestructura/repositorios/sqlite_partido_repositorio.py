import sqlite3
from dataclasses import replace

from dominio.entidades.club import Club
from dominio.entidades.partido import (
    ID_CLUB_NUEVO,
    AltaPlantelRival,
    BoxscoreFila,
    EstadisticaEquipo,
    JugadorPartido,
    LiderClub,
    Partido,
    PartidoCuarto,
    PartidoResumen,
    TotalesEquipoFila,
)
from dominio.repositorios.partido_repositorio import PartidoRepositorio
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.logger import get_logger
from infraestructura.persistencia.sync_helpers import ahora_utc, nuevo_sync_id, registrar_outbox

logger = get_logger(__name__)


class SqlitePartidoRepositorio(PartidoRepositorio):
    def __init__(self, conexion: sqlite3.Connection):
        """
        Funcion que se encarga de inicializar el repositorio de partidos

        Args:
            conexion (sqlite3.Connection): Conexion a la base de datos SQLite.
        """
        self.conexion = conexion

    def _row_to_entity_Partido(self, row: sqlite3.Row) -> Partido:
        """
        Esta funcion toma una fila de la tabla partido de la base de datos y la convierte en una instancia,
        que es una entidad del dominio de la aplicacion, en este caso un objeto de la clase Partido

        Args:
            row (sqlite3.Row): Fila de la tabla partido de la BD

        Returns:
            Partido: Retorna una instancia de la entidad Partido construida a partir de la fila de la base de datos.
        """
        return Partido(
            fecha=row["fecha"],
            estadio=row["estadio"],
            idCompetencia=row["idCompetencia"],
            idCategoria=row["idCategoria"],
            idClubLocal=row["idClubLocal"],
            idClubVisitante=row["idClubVisitante"],
            idPartido=row["idPartido"],
        )

    def buscar_por_club(self, id_club: int) -> list[Partido] | None:
        """
        Funcion que se encarga de buscar los partidos en los cuales participo un determinado club

        Args:
            id_club (int): ID del club para el cual se buscan los partidos.

        Returns:
            list[Partido] | None: Retorna una lista de partidos en los cuales participo el club asociado o
            Retorna None si no encuentra ninguna
        """
        cursor = self.conexion.cursor()

        query = "SELECT * FROM partido WHERE deleted_at IS NULL AND (idClubLocal = ? OR idClubVisitante = ?)"
        cursor.execute(query, (id_club, id_club))
        rows = cursor.fetchall()
        if not rows:
            return None
        return [self._row_to_entity_Partido(row) for row in rows]

    def buscar_por_id(self, idPartido: int) -> Partido | None:
        """
        Funcion que se encarga de buscar un partido por su ID en el cual fue registrado en la BD
        en el caso de que exista, retorna el partido, sino retorna None si no se encuentra
        Args:
            idPartido (int): ID del partido a buscar.

        Returns:
            Partido | None: Retorna el partido encontrado o None si no se encuentra.
        """
        cursor = self.conexion.cursor()

        query = "SELECT * FROM partido WHERE idPartido = ? AND deleted_at IS NULL"
        cursor.execute(query, (idPartido,))
        row = cursor.fetchone()
        if row is None:
            return None
        return self._row_to_entity_Partido(row)

    def guardar_partido(self, partido: Partido) -> Partido | None:
        """
        Funcion que se encarga de guardar un partido en la BD
        Args:
            partido (Partido): Entidad Partido a guardar.

        Returns:
            Partido | None: Retorna el partido guardado con su ID asignado en la BD.
                Si falla la base, lanza `PersistenciaError`.
        """
        try:
            with self.conexion:
                cursor = self.conexion.cursor()
                cursor.execute(
                    "SELECT 1 FROM competencia WHERE idCompetencia = ? AND deleted_at IS NULL;",
                    (partido.idCompetencia,),
                )
                if cursor.fetchone() is None:
                    logger.warning(
                        "No se pudo guardar partido: competencia inexistente (idCompetencia=%s)",
                        partido.idCompetencia,
                    )
                    return None

                cursor.execute(
                    "SELECT 1 FROM categoria WHERE idCategoria = ? AND deleted_at IS NULL;",
                    (partido.idCategoria,),
                )
                if cursor.fetchone() is None:
                    logger.warning(
                        "No se pudo guardar partido: categoria inexistente (idCategoria=%s)",
                        partido.idCategoria,
                    )
                    return None

                cursor.execute(
                    "SELECT idClub FROM club WHERE deleted_at IS NULL AND idClub IN (?, ?);",
                    (partido.idClubLocal, partido.idClubVisitante),
                )
                if len(cursor.fetchall()) < 2:
                    logger.warning(
                        "No se pudo guardar partido: club local o visitante inexistente "
                        "(idClubLocal=%s, idClubVisitante=%s)",
                        partido.idClubLocal,
                        partido.idClubVisitante,
                    )
                    return None

                sync_id = nuevo_sync_id()
                ahora = ahora_utc()
                cursor.execute(
                    """
                    INSERT INTO partido (
                        fecha, estadio, idCompetencia, idCategoria, idClubLocal, idClubVisitante,
                        sync_id, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        partido.fecha,
                        partido.estadio,
                        partido.idCompetencia,
                        partido.idCategoria,
                        partido.idClubLocal,
                        partido.idClubVisitante,
                        sync_id,
                        ahora,
                    ),
                )
                id_partido = cursor.lastrowid
                registrar_outbox(cursor, "partido", sync_id, "UPSERT", creado_en=ahora)
        except sqlite3.Error as e:
            raise PersistenciaError("No se pudo guardar el partido.") from e

        try:
            return Partido(
                fecha=partido.fecha,
                estadio=partido.estadio,
                idCompetencia=partido.idCompetencia,
                idCategoria=partido.idCategoria,
                idClubLocal=partido.idClubLocal,
                idClubVisitante=partido.idClubVisitante,
                idPartido=id_partido,
            )
        except TypeError as e:
            logger.critical(f"""Partido guardado (id_partido={id_partido})
                                pero no se pudo reconstruir el objeto de retorno: {e}""")
            raise

    def guardar_boxscore(self, boxscore: JugadorPartido) -> JugadorPartido | None:
        """
        Funcion que se encarga de guardar un boxscore de un jugador en un partido especifico en la BD
        Args:
            boxscore (JugadorPartido): Entidad JugadorPartido a guardar.

        Returns:
            JugadorPartido | None: Retorna el boxscore guardado con su ID asignado en la BD.
                Si falla la base, lanza `PersistenciaError`.
        """
        try:
            with self.conexion:
                cursor = self.conexion.cursor()

                cursor.execute(
                    "SELECT 1 FROM partido WHERE idPartido = ? AND deleted_at IS NULL;",
                    (boxscore.idPartido,),
                )
                if cursor.fetchone() is None:
                    return None

                cursor.execute(
                    "SELECT 1 FROM jugador WHERE idJugador = ? AND deleted_at IS NULL;",
                    (boxscore.idJugador,),
                )
                if cursor.fetchone() is None:
                    return None

                cursor.execute(
                    "SELECT 1 FROM club WHERE idClub = ? AND deleted_at IS NULL;",
                    (boxscore.idClub,),
                )
                if cursor.fetchone() is None:
                    return None

                if boxscore.idPartido is None:
                    return None
                self._guardar_fila_boxscore(
                    cursor,
                    boxscore.idPartido,
                    boxscore,
                    ahora_utc(),
                    permitir_actualizar_activa=False,
                )
        except sqlite3.Error as e:
            raise PersistenciaError("No se pudo guardar la fila del boxscore.") from e

        try:
            return JugadorPartido(
                idJugador=boxscore.idJugador,
                idPartido=boxscore.idPartido,
                idClub=boxscore.idClub,
                minutosJugados=boxscore.minutosJugados,
                puntos=boxscore.puntos,
                t2c=boxscore.t2c,
                t2l=boxscore.t2l,
                t3c=boxscore.t3c,
                t3l=boxscore.t3l,
                t1c=boxscore.t1c,
                t1l=boxscore.t1l,
                rebotesDef=boxscore.rebotesDef,
                rebotesOf=boxscore.rebotesOf,
                asistencias=boxscore.asistencias,
                recuperos=boxscore.recuperos,
                perdidas=boxscore.perdidas,
                taponesRecibidos=boxscore.taponesRecibidos,
                taponesRealizados=boxscore.taponesRealizados,
                faltasRecibidas=boxscore.faltasRecibidas,
                faltasCometidas=boxscore.faltasCometidas,
            )
        except TypeError as e:
            logger.critical(f"""Boxscore guardado pero no se pudo reconstruir el objeto de retorno: {e}""")
            raise

    def save_with_boxscore(
        self,
        partido: Partido,
        boxscore: list[JugadorPartido],
        cuartos: list[PartidoCuarto] | None = None,
        totales: list[EstadisticaEquipo] | None = None,
        alta_rival: AltaPlantelRival | None = None,
        club_rival_nuevo: Club | None = None,
    ) -> tuple[Partido, list[JugadorPartido]] | None:
        """
            Función que se encarga de guardar el partido, el boxscore de todos los jugadores y
            opcionalmente los puntos por cuarto en una única transacción atómica.

        US-113: en la misma transaccion guarda los totales de los equipos sin boxscore (`totales`) y da de
        alta lo que falte del plantel rival (`alta_rival`): su inscripcion y lista si no las tenia, los
        jugadores existentes que hay que habilitar y los jugadores nuevos (con su vinculo al club).

        US-114: con `partido.idPartido` actualiza ese partido y reemplaza su boxscore, cuartos y totales
        (edicion). Con `club_rival_nuevo` crea el club rival primero, en la misma transaccion: si algo falla
        despues, tampoco queda el club.

        Utiliza el context manager de sqlite3 que realiza
        COMMIT automático al salir sin error o ROLLBACK ante cualquier excepción.
        Si falla cualquier fila del boxscore o de los cuartos, el partido tampoco queda guardado.

        Args:
            partido (Partido): Entidad Partido a guardar.
            boxscore (list[JugadorPartido]): Filas de estadísticas individuales a guardar.
            cuartos (list[PartidoCuarto] | None): Puntos por cuarto/prórroga opcionales.
            totales (list[EstadisticaEquipo] | None): Totales de los equipos que no tienen boxscore por jugador.
            alta_rival (AltaPlantelRival | None): Inscripcion, lista y jugadores del rival a dar de alta.
            club_rival_nuevo (Club | None): Club rival a crear; donde aparece `ID_CLUB_NUEVO` va su id real.

        Returns:
            tuple[Partido, list[JugadorPartido]] | None: Partido y boxscore guardados (los jugadores nuevos
            ya con su id real). Si falla la base, lanza `PersistenciaError`.
        """
        try:
            with self.conexion:
                cursor = self.conexion.cursor()
                ahora = ahora_utc()

                if club_rival_nuevo is not None:
                    id_club_rival = self._insertar_o_reactivar_club(cursor, club_rival_nuevo.nombre, ahora)
                    partido, boxscore, cuartos, totales, alta_rival = self._con_club_nuevo(
                        id_club_rival, partido, boxscore, cuartos, totales, alta_rival
                    )

                # Validar que la competencia, la categoría y los clubes del partido existan activos.
                cursor.execute(
                    "SELECT 1 FROM competencia WHERE idCompetencia = ? AND deleted_at IS NULL;",
                    (partido.idCompetencia,),
                )
                if cursor.fetchone() is None:
                    raise sqlite3.IntegrityError(f"La competencia con id {partido.idCompetencia} no existe.")

                cursor.execute(
                    "SELECT 1 FROM categoria WHERE idCategoria = ? AND deleted_at IS NULL;",
                    (partido.idCategoria,),
                )
                if cursor.fetchone() is None:
                    raise sqlite3.IntegrityError(f"La categoria con id {partido.idCategoria} no existe.")

                cursor.execute(
                    "SELECT COUNT(*) FROM club WHERE deleted_at IS NULL AND idClub IN (?, ?);",
                    (partido.idClubLocal, partido.idClubVisitante),
                )
                if cursor.fetchone()[0] < 2:
                    raise sqlite3.IntegrityError("El club local o visitante no existe.")

                # 2. Validar que todos los jugadores y clubes del boxscore existan activos.
                jugadores_ids = {bs.idJugador for bs in boxscore}

                if jugadores_ids:  # Solo validar si la lista no está vacía
                    placeholders = ",".join("?" for _ in jugadores_ids)
                    # El f-string solo arma los "?"; los valores van aparte, como parametros
                    cursor.execute(
                        f"SELECT idJugador FROM jugador WHERE deleted_at IS NULL AND idJugador IN ({placeholders})",  # noqa: S608
                        tuple(jugadores_ids),
                    )
                    jugadores_existentes_ids = {row[0] for row in cursor.fetchall()}

                    jugadores_faltantes = sorted(jugadores_ids - jugadores_existentes_ids)

                    if jugadores_faltantes:
                        raise sqlite3.IntegrityError(
                            f"Jugadores faltantes en boxscore (idJugador): {jugadores_faltantes}"
                        )

                # --- Fin Validación ---

                # US-113: alta del plantel rival (antes del boxscore, que referencia a sus jugadores)
                filas_a_insertar = list(boxscore)
                if alta_rival is not None:
                    filas_a_insertar += self._dar_de_alta_plantel_rival(cursor, alta_rival, ahora)

                datos_partido = (
                    partido.fecha,
                    partido.estadio,
                    partido.idCompetencia,
                    partido.idCategoria,
                    partido.idClubLocal,
                    partido.idClubVisitante,
                )
                if partido.idPartido is None:
                    es_edicion = False
                    sync_id_partido = nuevo_sync_id()
                    cursor.execute(
                        """
                        INSERT INTO partido (
                            fecha, estadio, idCompetencia, idCategoria, idClubLocal, idClubVisitante,
                            sync_id, updated_at
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (*datos_partido, sync_id_partido, ahora),
                    )
                    id_partido_raw = cursor.lastrowid
                    if id_partido_raw is None:
                        raise sqlite3.DatabaseError("SQLite no devolvio el id del partido recien insertado")
                    id_partido = id_partido_raw
                    registrar_outbox(cursor, "partido", sync_id_partido, "UPSERT", creado_en=ahora)
                else:
                    # US-114 / US-231: edicion preservando sync_id del partido y sus filas hijas
                    es_edicion = True
                    id_partido = partido.idPartido
                    fila_partido = cursor.execute(
                        "SELECT sync_id FROM partido WHERE idPartido = ? AND deleted_at IS NULL;",
                        (id_partido,),
                    ).fetchone()
                    if fila_partido is None:
                        raise sqlite3.IntegrityError(f"El partido con id {id_partido} no existe.")
                    sync_id_partido = (
                        str(fila_partido["sync_id"]) if fila_partido["sync_id"] is not None else nuevo_sync_id()
                    )
                    cursor.execute(
                        """
                        UPDATE partido SET fecha = ?, estadio = ?, idCompetencia = ?, idCategoria = ?,
                            idClubLocal = ?, idClubVisitante = ?, sync_id = ?, updated_at = ?
                        WHERE idPartido = ? AND deleted_at IS NULL
                        """,
                        (*datos_partido, sync_id_partido, ahora, id_partido),
                    )
                    registrar_outbox(cursor, "partido", sync_id_partido, "UPSERT", creado_en=ahora)

                # Sincronizar filas del boxscore
                ids_jugadores_nuevos = [bs.idJugador for bs in filas_a_insertar]
                if len(set(ids_jugadores_nuevos)) != len(ids_jugadores_nuevos):
                    raise sqlite3.IntegrityError("Jugador duplicado en el boxscore del partido.")
                if es_edicion:
                    self._marcar_eliminados_fuera_de_conjunto(
                        cursor,
                        "jugadorPartido",
                        id_partido,
                        "idJugador",
                        set(ids_jugadores_nuevos),
                        ahora,
                    )

                filas_guardadas = []
                for bs in filas_a_insertar:
                    self._guardar_fila_boxscore(
                        cursor,
                        id_partido,
                        bs,
                        ahora,
                        permitir_actualizar_activa=es_edicion,
                    )
                    filas_guardadas.append(bs)

                # Sincronizar puntos por cuarto
                lista_cuartos = list(cuartos or [])
                claves_cuartos = [(c.idClub, c.nroCuarto) for c in lista_cuartos]
                if len(set(claves_cuartos)) != len(claves_cuartos):
                    raise sqlite3.IntegrityError("Cuarto duplicado en el partido.")
                if es_edicion:
                    self._marcar_cuartos_eliminados(cursor, id_partido, set(claves_cuartos), ahora)
                for cuarto in lista_cuartos:
                    self._guardar_fila_cuarto(cursor, id_partido, cuarto, ahora, permitir_actualizar_activa=es_edicion)

                # Sincronizar totales por equipo
                lista_totales = list(totales or [])
                ids_clubes_totales = [tot.idClub for tot in lista_totales]
                if len(set(ids_clubes_totales)) != len(ids_clubes_totales):
                    raise sqlite3.IntegrityError("Club duplicado en los totales del partido.")
                if es_edicion:
                    self._marcar_eliminados_fuera_de_conjunto(
                        cursor,
                        "estadisticaEquipoPartido",
                        id_partido,
                        "idClub",
                        set(ids_clubes_totales),
                        ahora,
                    )
                for tot in lista_totales:
                    self._guardar_fila_total_equipo(
                        cursor,
                        id_partido,
                        tot,
                        ahora,
                        permitir_actualizar_activa=es_edicion,
                    )

            partido_guardado = Partido(
                fecha=partido.fecha,
                estadio=partido.estadio,
                idCompetencia=partido.idCompetencia,
                idCategoria=partido.idCategoria,
                idClubLocal=partido.idClubLocal,
                idClubVisitante=partido.idClubVisitante,
                idPartido=id_partido,
            )
            return (partido_guardado, filas_guardadas)

        except sqlite3.Error as e:
            # Contexto sin nombres para el log; el traceback lo registra quien muestra el error.
            logger.error(
                "save_with_boxscore revertido: partido(fecha=%s, competencia=%s, local=%s, visitante=%s) filas=%s",
                partido.fecha,
                partido.idCompetencia,
                partido.idClubLocal,
                partido.idClubVisitante,
                len(boxscore),
            )
            raise PersistenciaError("No se pudo guardar el partido.") from e

    @staticmethod
    def _insertar_o_reactivar_club(cursor: sqlite3.Cursor, nombre: str, ahora: str) -> int:
        borrado = cursor.execute(
            "SELECT idClub, sync_id FROM club WHERE nombre = ? AND deleted_at IS NOT NULL;",
            (nombre,),
        ).fetchone()
        if borrado is not None:
            id_club = int(borrado["idClub"])
            sync_id = str(borrado["sync_id"]) if borrado["sync_id"] is not None else nuevo_sync_id()
            cursor.execute(
                "UPDATE club SET sync_id = ?, updated_at = ?, deleted_at = NULL WHERE idClub = ?;",
                (sync_id, ahora, id_club),
            )
            registrar_outbox(cursor, "club", sync_id, "UPSERT", creado_en=ahora)
            return id_club

        sync_id = nuevo_sync_id()
        cursor.execute(
            "INSERT INTO club (nombre, sync_id, updated_at) VALUES (?, ?, ?);",
            (nombre, sync_id, ahora),
        )
        id_club_nuevo = cursor.lastrowid
        if id_club_nuevo is None:
            raise sqlite3.DatabaseError("SQLite no devolvio el id del club rival recien creado")
        registrar_outbox(cursor, "club", sync_id, "UPSERT", creado_en=ahora)
        return id_club_nuevo

    @staticmethod
    def _guardar_fila_boxscore(
        cursor: sqlite3.Cursor,
        id_partido: int,
        bs: JugadorPartido,
        ahora: str,
        *,
        permitir_actualizar_activa: bool,
    ) -> None:
        existente = cursor.execute(
            "SELECT sync_id, deleted_at FROM jugadorPartido WHERE idJugador = ? AND idPartido = ?;",
            (bs.idJugador, id_partido),
        ).fetchone()
        if existente is not None and (permitir_actualizar_activa or existente["deleted_at"] is not None):
            sync_id = str(existente["sync_id"]) if existente["sync_id"] is not None else nuevo_sync_id()
            cursor.execute(
                """
                UPDATE jugadorPartido
                SET idClub = ?, minutosJugados = ?, puntos = ?,
                    T2C = ?, T2L = ?, T3C = ?, T3L = ?, T1C = ?, T1L = ?,
                    rebotesDef = ?, rebotesOf = ?, asistencias = ?, recuperos = ?, perdidas = ?,
                    taponesRecibidos = ?, taponesRealizados = ?, faltasRecibidas = ?, faltasCometidas = ?,
                    sync_id = ?, updated_at = ?, deleted_at = NULL
                WHERE idJugador = ? AND idPartido = ?;
                """,
                (
                    bs.idClub,
                    bs.minutosJugados,
                    bs.puntos,
                    bs.t2c,
                    bs.t2l,
                    bs.t3c,
                    bs.t3l,
                    bs.t1c,
                    bs.t1l,
                    bs.rebotesDef,
                    bs.rebotesOf,
                    bs.asistencias,
                    bs.recuperos,
                    bs.perdidas,
                    bs.taponesRecibidos,
                    bs.taponesRealizados,
                    bs.faltasRecibidas,
                    bs.faltasCometidas,
                    sync_id,
                    ahora,
                    bs.idJugador,
                    id_partido,
                ),
            )
            registrar_outbox(cursor, "jugadorPartido", sync_id, "UPSERT", creado_en=ahora)
            return

        sync_id = nuevo_sync_id()
        cursor.execute(
            """
            INSERT INTO jugadorPartido
            (idJugador, idPartido, idClub, minutosJugados, puntos,
             T2C, T2L, T3C, T3L, T1C, T1L,
             rebotesDef, rebotesOf, asistencias, recuperos, perdidas,
             taponesRecibidos, taponesRealizados, faltasRecibidas, faltasCometidas,
             sync_id, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                bs.idJugador,
                id_partido,
                bs.idClub,
                bs.minutosJugados,
                bs.puntos,
                bs.t2c,
                bs.t2l,
                bs.t3c,
                bs.t3l,
                bs.t1c,
                bs.t1l,
                bs.rebotesDef,
                bs.rebotesOf,
                bs.asistencias,
                bs.recuperos,
                bs.perdidas,
                bs.taponesRecibidos,
                bs.taponesRealizados,
                bs.faltasRecibidas,
                bs.faltasCometidas,
                sync_id,
                ahora,
            ),
        )
        registrar_outbox(cursor, "jugadorPartido", sync_id, "UPSERT", creado_en=ahora)

    @staticmethod
    def _guardar_fila_cuarto(
        cursor: sqlite3.Cursor,
        id_partido: int,
        cuarto: PartidoCuarto,
        ahora: str,
        *,
        permitir_actualizar_activa: bool,
    ) -> None:
        existente = cursor.execute(
            "SELECT sync_id, deleted_at FROM partidoCuarto WHERE idPartido = ? AND idClub = ? AND nroCuarto = ?;",
            (id_partido, cuarto.idClub, cuarto.nroCuarto),
        ).fetchone()
        if existente is not None and (permitir_actualizar_activa or existente["deleted_at"] is not None):
            sync_id = str(existente["sync_id"]) if existente["sync_id"] is not None else nuevo_sync_id()
            cursor.execute(
                """
                UPDATE partidoCuarto
                SET puntos = ?, sync_id = ?, updated_at = ?, deleted_at = NULL
                WHERE idPartido = ? AND idClub = ? AND nroCuarto = ?;
                """,
                (cuarto.puntos, sync_id, ahora, id_partido, cuarto.idClub, cuarto.nroCuarto),
            )
            registrar_outbox(cursor, "partidoCuarto", sync_id, "UPSERT", creado_en=ahora)
            return

        sync_id = nuevo_sync_id()
        cursor.execute(
            """
            INSERT INTO partidoCuarto (idPartido, idClub, nroCuarto, puntos, sync_id, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (id_partido, cuarto.idClub, cuarto.nroCuarto, cuarto.puntos, sync_id, ahora),
        )
        registrar_outbox(cursor, "partidoCuarto", sync_id, "UPSERT", creado_en=ahora)

    @staticmethod
    def _guardar_fila_total_equipo(
        cursor: sqlite3.Cursor,
        id_partido: int,
        tot: EstadisticaEquipo,
        ahora: str,
        *,
        permitir_actualizar_activa: bool,
    ) -> None:
        existente = cursor.execute(
            "SELECT sync_id, deleted_at FROM estadisticaEquipoPartido WHERE idPartido = ? AND idClub = ?;",
            (id_partido, tot.idClub),
        ).fetchone()
        if existente is not None and (permitir_actualizar_activa or existente["deleted_at"] is not None):
            sync_id = str(existente["sync_id"]) if existente["sync_id"] is not None else nuevo_sync_id()
            cursor.execute(
                """
                UPDATE estadisticaEquipoPartido
                SET puntos = ?, T2C = ?, T2L = ?, T3C = ?, T3L = ?, T1C = ?, T1L = ?,
                    rebotesDef = ?, rebotesOf = ?, asistencias = ?, recuperos = ?, perdidas = ?,
                    taponesRecibidos = ?, taponesRealizados = ?, faltasRecibidas = ?, faltasCometidas = ?,
                    sync_id = ?, updated_at = ?, deleted_at = NULL
                WHERE idPartido = ? AND idClub = ?;
                """,
                (
                    tot.puntos,
                    tot.t2c,
                    tot.t2l,
                    tot.t3c,
                    tot.t3l,
                    tot.t1c,
                    tot.t1l,
                    tot.rebotesDef,
                    tot.rebotesOf,
                    tot.asistencias,
                    tot.recuperos,
                    tot.perdidas,
                    tot.taponesRecibidos,
                    tot.taponesRealizados,
                    tot.faltasRecibidas,
                    tot.faltasCometidas,
                    sync_id,
                    ahora,
                    id_partido,
                    tot.idClub,
                ),
            )
            registrar_outbox(cursor, "estadisticaEquipoPartido", sync_id, "UPSERT", creado_en=ahora)
            return

        sync_id = nuevo_sync_id()
        cursor.execute(
            """
            INSERT INTO estadisticaEquipoPartido
            (idPartido, idClub, puntos, T2C, T2L, T3C, T3L, T1C, T1L,
             rebotesDef, rebotesOf, asistencias, recuperos, perdidas,
             taponesRecibidos, taponesRealizados, faltasRecibidas, faltasCometidas,
             sync_id, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                id_partido,
                tot.idClub,
                tot.puntos,
                tot.t2c,
                tot.t2l,
                tot.t3c,
                tot.t3l,
                tot.t1c,
                tot.t1l,
                tot.rebotesDef,
                tot.rebotesOf,
                tot.asistencias,
                tot.recuperos,
                tot.perdidas,
                tot.taponesRecibidos,
                tot.taponesRealizados,
                tot.faltasRecibidas,
                tot.faltasCometidas,
                sync_id,
                ahora,
            ),
        )
        registrar_outbox(cursor, "estadisticaEquipoPartido", sync_id, "UPSERT", creado_en=ahora)

    @staticmethod
    def _marcar_eliminados_fuera_de_conjunto(
        cursor: sqlite3.Cursor,
        tabla: str,
        id_partido: int,
        columna_clave: str,
        claves_activas: set[int],
        ahora: str,
    ) -> None:
        filas = cursor.execute(
            f"SELECT {columna_clave}, sync_id FROM {tabla} WHERE idPartido = ? AND deleted_at IS NULL;",  # noqa: S608
            (id_partido,),
        ).fetchall()
        for fila in filas:
            clave = int(fila[0])
            if clave in claves_activas:
                continue
            sync_id = str(fila["sync_id"]) if fila["sync_id"] is not None else nuevo_sync_id()
            cursor.execute(
                f"UPDATE {tabla} SET sync_id = ?, updated_at = ?, deleted_at = ? "  # noqa: S608
                f"WHERE idPartido = ? AND {columna_clave} = ? AND deleted_at IS NULL;",
                (sync_id, ahora, ahora, id_partido, clave),
            )
            registrar_outbox(cursor, tabla, sync_id, "DELETE", creado_en=ahora)

    @staticmethod
    def _marcar_cuartos_eliminados(
        cursor: sqlite3.Cursor,
        id_partido: int,
        claves_activas: set[tuple[int, int]],
        ahora: str,
    ) -> None:
        filas = cursor.execute(
            "SELECT idClub, nroCuarto, sync_id FROM partidoCuarto WHERE idPartido = ? AND deleted_at IS NULL;",
            (id_partido,),
        ).fetchall()
        for fila in filas:
            clave = (int(fila["idClub"]), int(fila["nroCuarto"]))
            if clave in claves_activas:
                continue
            sync_id = str(fila["sync_id"]) if fila["sync_id"] is not None else nuevo_sync_id()
            cursor.execute(
                "UPDATE partidoCuarto SET sync_id = ?, updated_at = ?, deleted_at = ? "
                "WHERE idPartido = ? AND idClub = ? AND nroCuarto = ? AND deleted_at IS NULL;",
                (sync_id, ahora, ahora, id_partido, clave[0], clave[1]),
            )
            registrar_outbox(cursor, "partidoCuarto", sync_id, "DELETE", creado_en=ahora)

    @staticmethod
    def _marcar_filas_del_partido_eliminadas(cursor: sqlite3.Cursor, id_partido: int, ahora: str) -> None:
        """Marca como eliminadas (tombstone) las filas hijas del partido y las registra en sync_outbox."""
        SqlitePartidoRepositorio._marcar_eliminados_fuera_de_conjunto(
            cursor, "jugadorPartido", id_partido, "idJugador", set(), ahora
        )
        SqlitePartidoRepositorio._marcar_cuartos_eliminados(cursor, id_partido, set(), ahora)
        SqlitePartidoRepositorio._marcar_eliminados_fuera_de_conjunto(
            cursor, "estadisticaEquipoPartido", id_partido, "idClub", set(), ahora
        )

    @staticmethod
    def _con_club_nuevo(
        id_nuevo: int,
        partido: Partido,
        boxscore: list[JugadorPartido],
        cuartos: list[PartidoCuarto] | None,
        totales: list[EstadisticaEquipo] | None,
        alta_rival: AltaPlantelRival | None,
    ) -> tuple[
        Partido,
        list[JugadorPartido],
        list[PartidoCuarto] | None,
        list[EstadisticaEquipo] | None,
        AltaPlantelRival | None,
    ]:
        """Cambia `ID_CLUB_NUEVO` por el id real del club rival recien creado."""

        def real(id_club: int) -> int:
            return id_nuevo if id_club == ID_CLUB_NUEVO else id_club

        return (
            replace(partido, idClubLocal=real(partido.idClubLocal), idClubVisitante=real(partido.idClubVisitante)),
            [replace(b, idClub=real(b.idClub)) for b in boxscore],
            [replace(c, idClub=real(c.idClub)) for c in cuartos] if cuartos else cuartos,
            [replace(t, idClub=real(t.idClub)) for t in totales] if totales else totales,
            replace(alta_rival, idClub=real(alta_rival.idClub)) if alta_rival is not None else None,
        )

    def eliminar(self, id_partido: int) -> bool:
        """Marca el partido y sus filas hijas como eliminados (tombstone) en una transaccion (US-114, US-231).

        Args:
            id_partido (int): El partido a eliminar.

        Returns:
            bool: True si se elimino; False si no existia.
        """
        try:
            with self.conexion:
                cursor = self.conexion.cursor()
                fila = cursor.execute(
                    "SELECT sync_id FROM partido WHERE idPartido = ? AND deleted_at IS NULL;",
                    (id_partido,),
                ).fetchone()
                if fila is None:
                    return False
                sync_id = str(fila["sync_id"]) if fila["sync_id"] is not None else nuevo_sync_id()
                ahora = ahora_utc()
                self._marcar_filas_del_partido_eliminadas(cursor, id_partido, ahora)
                cursor.execute(
                    "UPDATE partido SET sync_id = ?, updated_at = ?, deleted_at = ? "
                    "WHERE idPartido = ? AND deleted_at IS NULL;",
                    (sync_id, ahora, ahora, id_partido),
                )
                registrar_outbox(cursor, "partido", sync_id, "DELETE", creado_en=ahora)
                return cursor.rowcount == 1
        except sqlite3.Error as e:
            raise PersistenciaError("No se pudo eliminar el partido.") from e

    def cuartos_por_partido(self, id_partido: int) -> list[PartidoCuarto]:
        """Puntos por cuarto del partido, ordenados por club y periodo (US-114)."""
        filas = self.conexion.execute(
            "SELECT idClub, nroCuarto, puntos FROM partidoCuarto "
            "WHERE idPartido = ? AND deleted_at IS NULL ORDER BY idClub, nroCuarto",
            (id_partido,),
        ).fetchall()
        return [
            PartidoCuarto(idClub=f["idClub"], nroCuarto=f["nroCuarto"], puntos=f["puntos"], idPartido=id_partido)
            for f in filas
        ]

    @staticmethod
    def _dar_de_alta_plantel_rival(cursor: sqlite3.Cursor, alta: AltaPlantelRival, ahora: str) -> list[JugadorPartido]:
        """
        Escribe, con el cursor de la transaccion en curso, lo que falta del plantel rival (US-113).

        No hace commit: lo hace el `with self.conexion` de `save_with_boxscore`, junto con el partido.

        Args:
            cursor (sqlite3.Cursor): Cursor de la transaccion abierta.
            alta (AltaPlantelRival): Que hay que crear o habilitar.
            ahora (str): Timestamp UTC de la transaccion.

        Returns:
            list[JugadorPartido]: Las estadisticas de los jugadores nuevos, ya con su id real.
        """
        id_lista = alta.idListaBuenaFe
        if id_lista is None:
            cursor.execute(
                "INSERT INTO inscripcion (idClub, idCategoria, idCompetencia) VALUES (?, ?, ?)",
                (alta.idClub, alta.idCategoria, alta.idCompetencia),
            )
            cursor.execute(
                "INSERT INTO listaBuenaFe (fechaPresentacion, idInscripcion) VALUES (?, ?)",
                (alta.fecha, cursor.lastrowid),
            )
            id_lista = cursor.lastrowid

        for id_jugador in alta.habilitar:
            cursor.execute(
                "INSERT OR IGNORE INTO jugadorListaBuenaFe (idJugador, idListaBuenaFe) VALUES (?, ?)",
                (id_jugador, id_lista),
            )

        filas_nuevas: list[JugadorPartido] = []
        for nuevo in alta.nuevos:
            sync_id = nuevo_sync_id()
            cursor.execute(
                "INSERT INTO jugador (nombre, apellido, anioNacimiento, sync_id, updated_at) VALUES (?, ?, ?, ?, ?)",
                (nuevo.jugador.nombre, nuevo.jugador.apellido, nuevo.jugador.anioNacimiento, sync_id, ahora),
            )
            id_nuevo = cursor.lastrowid
            if id_nuevo is None:
                raise sqlite3.DatabaseError("SQLite no devolvio el id del jugador rival recien insertado")
            registrar_outbox(cursor, "jugador", sync_id, "UPSERT", creado_en=ahora)
            cursor.execute(
                "INSERT INTO jugadorClub (idJugador, idClub, fechaDesde, fechaHasta) VALUES (?, ?, ?, NULL)",
                (id_nuevo, alta.idClub, alta.fecha),
            )
            cursor.execute(
                "INSERT INTO jugadorListaBuenaFe (idJugador, idListaBuenaFe) VALUES (?, ?)",
                (id_nuevo, id_lista),
            )
            filas_nuevas.append(replace(nuevo.estadistica, idJugador=id_nuevo, idClub=alta.idClub))
        return filas_nuevas

    def resumen_por_club(self, id_club: int) -> list[PartidoResumen]:
        """
        Funcion que se encarga de listar los partidos de un club (como local o visitante) con los nombres
        de la competencia y de los clubes, usando la vista `v_partidos_resumen`.

        Args:
            id_club (int): ID del club para el cual se buscan los partidos.

        Returns:
            list[PartidoResumen]: Partidos del club, del mas antiguo al mas reciente
            (lista vacia si el club no tiene partidos).
        """
        cursor = self.conexion.cursor()

        query = """
        SELECT id_partido, fecha_partido, estadio, competencia, anio_competencia, categoria, club_local, club_visitante,
               puntos_local, puntos_visitante
        FROM v_partidos_resumen
        WHERE id_club_local = ? OR id_club_visitante = ?
        ORDER BY fecha_partido, id_partido;
        """
        cursor.execute(query, (id_club, id_club))

        return [
            PartidoResumen(
                idPartido=row["id_partido"],
                fecha=row["fecha_partido"],
                estadio=row["estadio"],
                competencia=row["competencia"],
                anioCompetencia=row["anio_competencia"],
                clubLocal=row["club_local"],
                clubVisitante=row["club_visitante"],
                categoria=row["categoria"],
                puntosLocal=row["puntos_local"],
                puntosVisitante=row["puntos_visitante"],
            )
            for row in cursor.fetchall()
        ]

    def boxscore_por_partido(self, id_partido: int) -> list[BoxscoreFila]:
        """
        Devuelve el boxscore detallado de un partido leyendo la vista `v_boxscore_completo`.

        Args:
            id_partido (int): ID del partido cuyo boxscore se quiere consultar.

        Returns:
            list[BoxscoreFila]: Filas de estadisticas por jugador y club (lista vacia si no hay datos).
        """
        cursor = self.conexion.cursor()

        query = """
        SELECT
            id_partido, id_jugador, id_club, nombre_jugador, nombre_club,
            minutos_jugados, puntos, t2c, t2l, t3c, t3l, t1c, t1l,
            rebotes_def, rebotes_of, rebotes_totales, asistencias, recuperos, perdidas,
            tapones_recibidos, tapones_realizados, faltas_recibidas, faltas_cometidas
        FROM v_boxscore_completo
        WHERE id_partido = ?
        ORDER BY id_club, puntos DESC, nombre_jugador;
        """
        cursor.execute(query, (id_partido,))

        return [
            BoxscoreFila(
                idPartido=row["id_partido"],
                idJugador=row["id_jugador"],
                idClub=row["id_club"],
                nombreJugador=row["nombre_jugador"],
                nombreClub=row["nombre_club"],
                minutosJugados=float(row["minutos_jugados"]),
                puntos=row["puntos"],
                t2c=row["t2c"],
                t2l=row["t2l"],
                t3c=row["t3c"],
                t3l=row["t3l"],
                t1c=row["t1c"],
                t1l=row["t1l"],
                rebotesDef=row["rebotes_def"],
                rebotesOf=row["rebotes_of"],
                rebotesTotales=row["rebotes_totales"],
                asistencias=row["asistencias"],
                recuperos=row["recuperos"],
                perdidas=row["perdidas"],
                taponesRecibidos=row["tapones_recibidos"],
                taponesRealizados=row["tapones_realizados"],
                faltasRecibidas=row["faltas_recibidas"],
                faltasCometidas=row["faltas_cometidas"],
            )
            for row in cursor.fetchall()
        ]

    def totales_por_partido(self, id_partido: int) -> list[TotalesEquipoFila]:
        """
        Devuelve los totales de cada equipo de un partido leyendo `v_totales_equipo_partido` (US-113).

        Args:
            id_partido (int): ID del partido.

        Returns:
            list[TotalesEquipoFila]: Una fila por equipo con datos, el local primero (vacia si no hay datos).
        """
        cursor = self.conexion.cursor()
        cursor.execute(
            """
            SELECT t.*, c.nombre AS nombre_club
            FROM v_totales_equipo_partido AS t
                INNER JOIN club AS c ON c.idClub = t.id_club
                INNER JOIN partido AS p ON p.idPartido = t.id_partido
            WHERE t.id_partido = ?
              AND c.deleted_at IS NULL
              AND p.deleted_at IS NULL
            ORDER BY CASE WHEN t.id_club = p.idClubLocal THEN 0 ELSE 1 END;
            """,
            (id_partido,),
        )
        return [
            TotalesEquipoFila(
                idPartido=row["id_partido"],
                idClub=row["id_club"],
                nombreClub=row["nombre_club"],
                origen=row["origen"],
                puntos=row["puntos"],
                t2c=row["t2c"],
                t2l=row["t2l"],
                t3c=row["t3c"],
                t3l=row["t3l"],
                t1c=row["t1c"],
                t1l=row["t1l"],
                rebotesDef=row["rebotes_def"],
                rebotesOf=row["rebotes_of"],
                asistencias=row["asistencias"],
                recuperos=row["recuperos"],
                perdidas=row["perdidas"],
                taponesRecibidos=row["tapones_recibidos"],
                taponesRealizados=row["tapones_realizados"],
                faltasRecibidas=row["faltas_recibidas"],
                faltasCometidas=row["faltas_cometidas"],
            )
            for row in cursor.fetchall()
        ]

    def lideres_por_club(self, id_club: int, limite: int) -> list[LiderClub]:
        """
        Devuelve los jugadores del club ordenados por promedio de puntos, desde `v_lideres_club` (US-113).

        Args:
            id_club (int): ID del club.
            limite (int): Cuantos jugadores devolver como maximo.

        Returns:
            list[LiderClub]: Jugadores con al menos un partido en el club (lista vacia si no hay).
        """
        cursor = self.conexion.cursor()
        cursor.execute(
            """
            SELECT id_jugador, nombre_jugador, partidos_jugados, puntos_promedio, rebotes_promedio,
                   asistencias_promedio
            FROM v_lideres_club
            WHERE id_club = ?
            ORDER BY puntos_promedio DESC, nombre_jugador
            LIMIT ?;
            """,
            (id_club, limite),
        )
        return [
            LiderClub(
                idJugador=row["id_jugador"],
                nombreJugador=row["nombre_jugador"],
                partidosJugados=row["partidos_jugados"],
                puntosPromedio=float(row["puntos_promedio"]),
                rebotesPromedio=float(row["rebotes_promedio"]),
                asistenciasPromedio=float(row["asistencias_promedio"]),
            )
            for row in cursor.fetchall()
        ]
