import sqlite3

from dominio.entidades.club import Club
from dominio.entidades.jugador import Jugador, JugadorClub, JugadorConClub
from dominio.exceptions import VinculoActivoExistenteError
from dominio.repositorios.jugador_repositorio import JugadorRepositorio
from infraestructura.logger import get_logger
from infraestructura.persistencia.sync_helpers import ahora_utc, nuevo_sync_id, registrar_outbox
from utils import normalizar_texto

logger = get_logger(__name__)


class SqliteJugadorRepositorio(JugadorRepositorio):
    def __init__(self, conexion: sqlite3.Connection):
        """
        Inicializa el repositorio de jugadores con una conexión a la base de datos SQLite.

        Args:
            conexion (sqlite3.Connection):  Conexion a la base de datos SQLite.
        """
        self.conexion = conexion

    def _row_to_entity(self, row: sqlite3.Row) -> Jugador:
        """Convierte una fila de la base de datos en una entidad Jugador.

        Args:
            row (sqlite3.Row): Fila de la base de datos que representa un jugador.

        Returns:
            Jugador: Entidad Jugador construida a partir de la fila.
        """
        return Jugador(
            nombre=row["nombre"],
            apellido=row["apellido"],
            anioNacimiento=row["anioNacimiento"],
            idJugador=row["idJugador"],
        )

    def buscar_por_id(self, id_jugador: int) -> Jugador | None:
        """Funcion que se encarga de buscar un jugador por su ID en la base de datos en el cual fue registrado,
        en el caso de que exista, retorna el jugador, sino retorna None si no se encuentra

        Args:
            id_jugador (int): ID del jugador a buscar.

        Returns:
            Jugador | None: Retorna el jugador encontrado o None si no se encuentra.
        """
        cursor = self.conexion.cursor()

        query = "SELECT * FROM jugador WHERE idJugador = ? AND deleted_at IS NULL"
        cursor.execute(query, (id_jugador,))
        row = cursor.fetchone()

        if row is None:
            return None

        return self._row_to_entity(row)

    def buscar_por_club(self, idClub: int) -> list[Jugador]:
        """Funcion que se encarga de buscar los jugadores actuales de un club en la base de datos.
        Solo se consideran los vinculos vigentes (fechaHasta IS NULL): los jugadores que ya se
        fueron del club no aparecen.

        Args:
            idClub (int): ID del club del cual se quieren buscar los jugadores.

        Returns:
            list[Jugador]: Lista de jugadores con vinculo vigente en el club.
        """
        cursor = self.conexion.cursor()

        query = """
        SELECT j.idJugador,j.nombre,j.apellido,j.anioNacimiento
        FROM jugadorClub jc
        JOIN jugador j ON j.idJugador = jc.idJugador
        WHERE jc.idClub = ? AND jc.fechaHasta IS NULL AND j.deleted_at IS NULL;
        """
        cursor.execute(query, (idClub,))

        rows = cursor.fetchall()
        if not rows:
            return []

        resultado = []
        for r in rows:
            j_aux = self._row_to_entity(r)
            resultado.append(j_aux)
        return resultado

    def listar_conocidos_del_club(self, id_club: int) -> list[Jugador]:
        """
        Lista los jugadores que el club ya conoce, para reconocerlos por nombre al importar un listado (US-211).

        Entra quien tuvo algun vinculo con el club (vigente o cerrado) o figura en alguna de sus listas de buena fe,
        salvo que hoy tenga un vinculo vigente con otro club: ese ya es "de otro club" y nunca se empareja.

        Args:
            id_club (int): Club en el que se busca.

        Returns:
            list[Jugador]: Sin repetidos, ordenados por apellido y nombre.
        """
        cursor = self.conexion.cursor()
        cursor.execute(
            """
            SELECT j.idJugador, j.nombre, j.apellido, j.anioNacimiento
            FROM jugador AS j
            WHERE (
                EXISTS (SELECT 1 FROM jugadorClub AS jc WHERE jc.idJugador = j.idJugador AND jc.idClub = :club)
                OR EXISTS (
                    SELECT 1
                    FROM jugadorListaBuenaFe AS jl
                    JOIN listaBuenaFe AS l ON l.idListaBuenaFe = jl.idListaBuenaFe
                    JOIN inscripcion AS i ON i.idInscripcion = l.idInscripcion
                    WHERE jl.idJugador = j.idJugador AND i.idClub = :club
                )
            )
            AND NOT EXISTS (
                SELECT 1 FROM jugadorClub AS otro
                WHERE otro.idJugador = j.idJugador AND otro.fechaHasta IS NULL AND otro.idClub <> :club
            )
            ORDER BY j.apellido, j.nombre;
            """,
            {"club": id_club},
        )
        return [self._row_to_entity(row) for row in cursor.fetchall()]

    def buscar_por_nombre(self, texto: str) -> list[Jugador]:
        """
        Busca jugadores por nombre o apellido en toda la base (sin filtrar por club).

        La comparacion ignora mayusculas y tildes tanto en el texto buscado como en los datos
        guardados, y exige que todas las palabras buscadas aparezcan en el nombre completo.

        Args:
            texto (str): Nombre, apellido o fragmento a buscar.

        Returns:
            list[Jugador]: Jugadores coincidentes ordenados por apellido y nombre.
        """
        terminos = normalizar_texto(texto).split()
        if not terminos:
            return []

        cursor = self.conexion.cursor()
        cursor.execute(
            "SELECT idJugador, nombre, apellido, anioNacimiento FROM jugador "
            "WHERE deleted_at IS NULL ORDER BY apellido, nombre;"
        )
        coincidencias: list[Jugador] = []
        for row in cursor.fetchall():
            jugador = self._row_to_entity(row)
            nombre_normalizado = normalizar_texto(jugador.nombre_completo)
            if all(termino in nombre_normalizado for termino in terminos):
                coincidencias.append(jugador)
        return coincidencias

    def guardar(self, jugador: Jugador) -> Jugador | None:
        """Funcion que se encarga de guardar un jugador en la BD

        Args:
            jugador (Jugador): Entidad Jugador a guardar.

        Returns:
            Jugador | None: Retorna el jugador guardado con su ID asignado en la BD o None si ocurre un error.
        """
        try:
            with self.conexion:
                cursor = self.conexion.cursor()
                sync_id = nuevo_sync_id()
                ahora = ahora_utc()
                cursor.execute(
                    "INSERT INTO jugador (nombre, apellido, anioNacimiento, sync_id, updated_at) "
                    "VALUES (?, ?, ?, ?, ?);",
                    (jugador.nombre, jugador.apellido, jugador.anioNacimiento, sync_id, ahora),
                )
                id_jugador = cursor.lastrowid
                registrar_outbox(cursor, "jugador", sync_id, "UPSERT", creado_en=ahora)
        except sqlite3.Error as e:
            logger.error(f"Error al guardar Jugador: {e}", exc_info=True)
            return None

        try:
            return Jugador(
                nombre=jugador.nombre,
                apellido=jugador.apellido,
                anioNacimiento=jugador.anioNacimiento,
                idJugador=id_jugador,
            )
        except TypeError as e:
            logger.critical(f"""Jugador guardado (idJugador={id_jugador})
                                pero no se pudo reconstruir el objeto de retorno: {e}""")
            raise

    def actualizar(self, jugador: Jugador) -> Jugador | None:
        """Actualiza nombre, apellido y anioNacimiento de un jugador existente.

        Args:
            jugador (Jugador): Entidad con `idJugador` asignado y los nuevos datos validados.

        Returns:
            Jugador | None: El jugador actualizado o None si no existe o falla SQLite.
        """
        if jugador.idJugador is None:
            return None
        try:
            with self.conexion:
                cursor = self.conexion.cursor()
                fila = cursor.execute(
                    "SELECT sync_id FROM jugador WHERE idJugador = ? AND deleted_at IS NULL;",
                    (jugador.idJugador,),
                ).fetchone()
                if fila is None:
                    return None
                sync_id = str(fila["sync_id"]) if fila["sync_id"] is not None else nuevo_sync_id()
                ahora = ahora_utc()
                cursor.execute(
                    "UPDATE jugador SET nombre = ?, apellido = ?, anioNacimiento = ?, sync_id = ?, updated_at = ? "
                    "WHERE idJugador = ? AND deleted_at IS NULL;",
                    (jugador.nombre, jugador.apellido, jugador.anioNacimiento, sync_id, ahora, jugador.idJugador),
                )
                registrar_outbox(cursor, "jugador", sync_id, "UPSERT", creado_en=ahora)
        except sqlite3.Error as e:
            logger.error(f"Error al actualizar Jugador: {e}", exc_info=True)
            return None
        if cursor.rowcount == 0:
            return None
        return Jugador(
            nombre=jugador.nombre,
            apellido=jugador.apellido,
            anioNacimiento=jugador.anioNacimiento,
            idJugador=jugador.idJugador,
        )

    def jugador_en_uso(self, id_jugador: int) -> bool:
        """Indica si el jugador tiene estadisticas de partidos o esta en alguna lista de buena fe."""
        cursor = self.conexion.cursor()
        cursor.execute(
            """
            SELECT EXISTS (SELECT 1 FROM jugadorPartido WHERE idJugador = ? AND deleted_at IS NULL)
                OR EXISTS (SELECT 1 FROM jugadorListaBuenaFe WHERE idJugador = ?);
            """,
            (id_jugador, id_jugador),
        )
        return bool(cursor.fetchone()[0])

    def eliminar(self, id_jugador: int) -> bool:
        """Marca el jugador como eliminado (tombstone) y limpia vinculos locales (US-231)."""
        try:
            with self.conexion:
                cursor = self.conexion.cursor()
                fila = cursor.execute(
                    "SELECT sync_id FROM jugador WHERE idJugador = ? AND deleted_at IS NULL;",
                    (id_jugador,),
                ).fetchone()
                if fila is None:
                    return False
                sync_id = str(fila["sync_id"]) if fila["sync_id"] is not None else nuevo_sync_id()
                ahora = ahora_utc()
                cursor.execute("DELETE FROM jugadorClub WHERE idJugador = ?;", (id_jugador,))
                cursor.execute("DELETE FROM jugadorListaBuenaFe WHERE idJugador = ?;", (id_jugador,))
                cursor.execute(
                    "UPDATE jugador SET sync_id = ?, updated_at = ?, deleted_at = ? "
                    "WHERE idJugador = ? AND deleted_at IS NULL;",
                    (sync_id, ahora, ahora, id_jugador),
                )
                registrar_outbox(cursor, "jugador", sync_id, "DELETE", creado_en=ahora)
        except sqlite3.Error as e:
            logger.error(f"Error al eliminar Jugador: {e}", exc_info=True)
            return False
        return cursor.rowcount > 0

    def link_to_club(self, jc: JugadorClub) -> JugadorClub | None:
        """
        Funcion que se encarga de linkear un jugador con un club en la base de datos.

        Args:
            jc (JugadorClub): Entidad JugadorClub a linkear.

        Returns:
            JugadorClub | None: Retorna el jugador linkeado con el club o None si ocurre un error.
        """
        try:
            cursor = self.conexion.cursor()
            query = "INSERT INTO jugadorClub (idJugador, idClub, fechaDesde) VALUES (?, ?, ?)"
            cursor.execute(query, (jc.idJugador, jc.idClub, jc.fechaDesde))
            self.conexion.commit()
        except sqlite3.IntegrityError as e:
            if str(e) == "UNIQUE constraint failed: jugadorClub.idJugador":
                raise VinculoActivoExistenteError(
                    f"El jugador (idJugador={jc.idJugador}), ya tiene un club activo"
                ) from e
            logger.error(f"Error al linkear jugador con club: {e}", exc_info=True)
            return None
        except sqlite3.Error as e:
            logger.error(f"Error al linkear jugador con club: {e}", exc_info=True)
            return None

        try:
            return JugadorClub(
                fechaDesde=jc.fechaDesde,
                fechaHasta=None,
                idJugador=jc.idJugador,
                idClub=jc.idClub,
            )
        except TypeError as e:
            logger.critical(f"""Jugador linkeado pero no se pudo reconstruir el objeto de retorno: {e}""")
            raise

    def club_activo(self, id_jugador: int) -> Club | None:
        """
        Funcion que se encarga de buscar el club activo de un jugador en la base de datos.

        Args:
            id_jugador (int): ID del jugador del cual se quiere buscar el club activo.
        Returns:
            Club | None: Retorna el club activo del jugador o None si no se encuentra.
        """
        cursor = self.conexion.cursor()

        query = """
        SELECT c.* FROM club c
        JOIN jugadorClub jc ON c.idClub = jc.idClub
        WHERE jc.idJugador = ? AND jc.fechaHasta IS NULL AND c.deleted_at IS NULL;
        """

        cursor.execute(query, (id_jugador,))
        row = cursor.fetchone()

        if row is None:
            return None

        return Club(nombre=row["nombre"], idClub=row["idClub"])

    def historial_vinculos(self, id_jugador: int) -> list[JugadorClub]:
        """
        Funcion que se encarga de devolver todos los vinculos de un jugador con clubes.

        Args:
            id_jugador (int): ID del jugador del cual se quiere obtener el historial.

        Returns:
            list[JugadorClub]: Vinculos vigentes y cerrados, del mas antiguo al mas reciente
            (lista vacia si el jugador nunca estuvo vinculado a un club).
        """
        cursor = self.conexion.cursor()

        query = """
        SELECT idJugador, idClub, fechaDesde, fechaHasta
        FROM jugadorClub
        WHERE idJugador = ?
        ORDER BY fechaDesde, idClub;
        """
        cursor.execute(query, (id_jugador,))

        return [
            JugadorClub(
                fechaDesde=row["fechaDesde"],
                fechaHasta=row["fechaHasta"],
                idJugador=row["idJugador"],
                idClub=row["idClub"],
            )
            for row in cursor.fetchall()
        ]

    def cerrar_vinculo(self, id_jugador: int, fecha_hasta: str) -> JugadorClub | None:
        """
        Funcion que se encarga de cerrar el vinculo vigente de un jugador con su club, cargando su fechaHasta.

        Args:
            id_jugador (int): ID del jugador que deja su club.
            fecha_hasta (str): Fecha de baja (AAAA-MM-DD). No puede ser anterior a la fecha de inicio del vinculo:
                la base lo rechaza con un CHECK.

        Returns:
            JugadorClub | None: El vinculo ya cerrado, o None si el jugador no tenia un vinculo vigente
            o si ocurre un error.
        """
        cursor = self.conexion.cursor()
        try:
            cursor.execute(
                "SELECT idClub, fechaDesde FROM jugadorClub WHERE idJugador = ? AND fechaHasta IS NULL;",
                (id_jugador,),
            )
            vigente = cursor.fetchone()
            if vigente is None:
                return None

            cursor.execute(
                "UPDATE jugadorClub SET fechaHasta = ? WHERE idJugador = ? AND idClub = ? AND fechaDesde = ?;",
                (fecha_hasta, id_jugador, vigente["idClub"], vigente["fechaDesde"]),
            )
            self.conexion.commit()
        except sqlite3.Error as e:
            logger.error(f"Error al cerrar el vinculo del jugador: {e}", exc_info=True)
            return None

        try:
            return JugadorClub(
                fechaDesde=vigente["fechaDesde"],
                fechaHasta=fecha_hasta,
                idJugador=id_jugador,
                idClub=vigente["idClub"],
            )
        except TypeError as e:
            logger.critical(f"""Vinculo cerrado pero no se pudo reconstruir el objeto de retorno: {e}""")
            raise

    def listar_con_club_actual(self) -> list[JugadorConClub]:
        """
        Lista todos los jugadores de la base con el nombre de su club vigente.

        Returns:
            list[JugadorConClub]: Ordenados por apellido y nombre. `nombreClub` es None si el jugador
                no tiene un vinculo abierto (fechaHasta NULL).
        """
        cursor = self.conexion.cursor()
        cursor.execute(
            """
            SELECT j.idJugador, j.nombre, j.apellido, j.anioNacimiento, c.nombre AS nombre_club
            FROM jugador AS j
            LEFT JOIN jugadorClub AS jc ON jc.idJugador = j.idJugador AND jc.fechaHasta IS NULL
            LEFT JOIN club AS c ON c.idClub = jc.idClub AND c.deleted_at IS NULL
            WHERE j.deleted_at IS NULL
            ORDER BY j.apellido, j.nombre;
            """
        )
        return [JugadorConClub(self._row_to_entity(row), row["nombre_club"]) for row in cursor.fetchall()]
