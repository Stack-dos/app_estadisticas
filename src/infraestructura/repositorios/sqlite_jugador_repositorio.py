import sqlite3

from dominio.entidades.club import Club
from dominio.entidades.jugador import Jugador, JugadorClub, JugadorConClub
from dominio.exceptions import VinculoActivoExistenteError
from dominio.repositorios.jugador_repositorio import JugadorRepositorio
from dominio.repositorios.persistencia_error import PersistenciaError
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
            Jugador | None: Retorna el jugador guardado con su ID asignado en la BD.
                Si falla la base, lanza `PersistenciaError`.
        """
        try:
            cursor = self.conexion.cursor()
            sync_id = nuevo_sync_id()
            ahora = ahora_utc()
            cursor.execute(
                "INSERT INTO jugador (nombre, apellido, anioNacimiento, sync_id, updated_at) VALUES (?, ?, ?, ?, ?);",
                (jugador.nombre, jugador.apellido, jugador.anioNacimiento, sync_id, ahora),
            )
            id_jugador = cursor.lastrowid
            registrar_outbox(cursor, "jugador", sync_id, "UPSERT", creado_en=ahora)
        except sqlite3.Error as e:
            raise PersistenciaError("No se pudo guardar el jugador.") from e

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
            Jugador | None: El jugador actualizado o None si no existe.
        """
        if jugador.idJugador is None:
            return None
        try:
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
            raise PersistenciaError("No se pudo actualizar el jugador.") from e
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
            raise PersistenciaError("No se pudo eliminar el jugador.") from e
        return cursor.rowcount > 0

    def link_to_club(self, jc: JugadorClub) -> JugadorClub | None:
        """
        Funcion que se encarga de linkear un jugador con un club en la base de datos.

        Args:
            jc (JugadorClub): Entidad JugadorClub a linkear.

        Returns:
            JugadorClub | None: Retorna el jugador linkeado con el club (si falla la base, lanza `PersistenciaError`).
        """
        try:
            cursor = self.conexion.cursor()
            query = "INSERT INTO jugadorClub (idJugador, idClub, fechaDesde) VALUES (?, ?, ?)"
            cursor.execute(query, (jc.idJugador, jc.idClub, jc.fechaDesde))
        except sqlite3.IntegrityError as e:
            if str(e) == "UNIQUE constraint failed: jugadorClub.idJugador":
                raise VinculoActivoExistenteError(
                    f"El jugador (idJugador={jc.idJugador}), ya tiene un club activo"
                ) from e
            raise PersistenciaError("No se pudo vincular el jugador con el club.") from e
        except sqlite3.Error as e:
            raise PersistenciaError("No se pudo vincular el jugador con el club.") from e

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
            JugadorClub | None: El vinculo ya cerrado, o None si el jugador no tenia un vinculo vigente.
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
        except sqlite3.Error as e:
            raise PersistenciaError("No se pudo cerrar el vínculo del jugador con el club.") from e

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

    def partidos_en_comun(self, id_jugador: int, id_otro: int) -> list[str]:
        """
        Busca los partidos en los que los dos tienen estadisticas (US-234).

        Args:
            id_jugador (int): Uno de los jugadores.
            id_otro (int): El otro.

        Returns:
            list[str]: `fecha: local vs visitante` de cada uno, por fecha.
        """
        filas = self.conexion.execute(
            """
            SELECT p.fecha || ': ' || l.nombre || ' vs ' || v.nombre AS texto
            FROM jugadorPartido AS a
            JOIN jugadorPartido AS b ON b.idPartido = a.idPartido AND b.idJugador = ? AND b.deleted_at IS NULL
            JOIN partido AS p ON p.idPartido = a.idPartido
            JOIN club AS l ON l.idClub = p.idClubLocal
            JOIN club AS v ON v.idClub = p.idClubVisitante
            WHERE a.idJugador = ? AND a.deleted_at IS NULL
            ORDER BY p.fecha, p.idPartido;
            """,
            (id_otro, id_jugador),
        )
        return [str(fila["texto"]) for fila in filas]

    def contar_a_mover(self, id_queda: int, id_absorbido: int) -> tuple[int, int]:
        """
        Cuenta lo que pasaria de un jugador al otro (US-234).

        Args:
            id_queda (int): Jugador que queda.
            id_absorbido (int): Jugador que desaparece.

        Returns:
            tuple[int, int]: Partidos y listas de buena fe. Las listas donde ya estan los dos no se cuentan.
        """
        fila = self.conexion.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM jugadorPartido WHERE idJugador = :absorbido AND deleted_at IS NULL),
                (SELECT COUNT(*) FROM jugadorListaBuenaFe WHERE idJugador = :absorbido AND idListaBuenaFe NOT IN (
                    SELECT idListaBuenaFe FROM jugadorListaBuenaFe WHERE idJugador = :queda
                ));
            """,
            {"queda": id_queda, "absorbido": id_absorbido},
        ).fetchone()
        return int(fila[0]), int(fila[1])

    def fusionar(self, id_queda: int, id_absorbido: int, vinculos: list[JugadorClub]) -> None:
        """
        Pasa todo lo del absorbido al que queda y lo elimina con su tombstone (US-234).

        Al outbox van los partidos movidos y la baja: los vinculos y las listas no tienen `sync_id` (ADR-012).

        Args:
            id_queda (int): Jugador que queda.
            id_absorbido (int): Jugador que desaparece.
            vinculos (list[JugadorClub]): Los vinculos con los que termina el que queda (`fusionar_vinculos`).
        """
        ids = (id_queda, id_absorbido)
        try:
            cursor = self.conexion.cursor()
            # Las listas donde ya estaban los dos se ignoran aca y las borra `eliminar`
            cursor.execute("UPDATE OR IGNORE jugadorListaBuenaFe SET idJugador = ? WHERE idJugador = ?;", ids)
            cursor.execute("DELETE FROM jugadorClub WHERE idJugador IN (?, ?);", ids)
            cursor.executemany(
                "INSERT INTO jugadorClub (idJugador, idClub, fechaDesde, fechaHasta) VALUES (?, ?, ?, ?);",
                [(id_queda, v.idClub, v.fechaDesde, v.fechaHasta) for v in vinculos],
            )
            self._mover_partidos(cursor, id_queda, id_absorbido)
        except sqlite3.Error as e:
            raise PersistenciaError("No se pudieron fusionar los jugadores.") from e
        self.eliminar(id_absorbido)

    def _mover_partidos(self, cursor: sqlite3.Cursor, id_queda: int, id_absorbido: int) -> None:
        """Cambia el jugador de cada fila de partido. Conserva su `sync_id`: es la misma fila, con otro dueño."""
        # Si al que queda lo sacaron de un partido que jugo el absorbido, su tombstone ocupa la clave primaria:
        # las dos filas cambian de dueño, pasando por un id que no existe (la FK se revisa recien en el commit).
        # El PRAGMA dura una transaccion: tiene que haber una abierta, por eso esto va despues de otra escritura
        cursor.execute("PRAGMA defer_foreign_keys = ON;")
        ahora = ahora_utc()
        filas = cursor.execute(
            "SELECT idPartido, sync_id FROM jugadorPartido WHERE idJugador = ? AND deleted_at IS NULL;",
            (id_absorbido,),
        ).fetchall()
        for fila in filas:
            id_partido = fila["idPartido"]
            sync_id = str(fila["sync_id"]) if fila["sync_id"] is not None else nuevo_sync_id()
            mover = "UPDATE jugadorPartido SET idJugador = ? WHERE idJugador = ? AND idPartido = ?;"
            cursor.execute(mover, (-id_queda, id_queda, id_partido))
            cursor.execute(
                "UPDATE jugadorPartido SET idJugador = ?, sync_id = ?, updated_at = ? "
                "WHERE idJugador = ? AND idPartido = ?;",
                (id_queda, sync_id, ahora, id_absorbido, id_partido),
            )
            cursor.execute(mover, (id_absorbido, -id_queda, id_partido))
            registrar_outbox(cursor, "jugadorPartido", sync_id, "UPSERT", creado_en=ahora)
