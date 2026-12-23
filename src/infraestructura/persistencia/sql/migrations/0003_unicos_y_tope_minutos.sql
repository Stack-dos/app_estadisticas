-- F10 (#136) / ADR-013: la base impide partidos e inscripciones repetidos y acepta prorrogas.
-- yoyo-migrations envuelve cada migracion en su propia transaccion, por eso no lleva BEGIN/COMMIT.

-- 1. Una inscripcion por club, categoria y competencia. inscripcion se borra en duro: no hace falta filtro.
CREATE UNIQUE INDEX IF NOT EXISTS uq_inscripcion_club_categoria_competencia
ON inscripcion (idClub, idCategoria, idCompetencia);

-- 2. Un partido por competencia, categoria, fecha y par de clubes, sin importar quien es local:
-- min/max ordenan el par. Solo cuentan los partidos no borrados (borrado logico de la US-231).
CREATE UNIQUE INDEX IF NOT EXISTS uq_partido_competencia_categoria_fecha_clubes
ON partido (idCompetencia, idCategoria, fecha, min(idClubLocal, idClubVisitante), max(idClubLocal, idClubVisitante))
WHERE deleted_at IS NULL;

-- 3. Tope de minutos de 48 a 50 (dos prorrogas de 5 sobre 40). SQLite no cambia un CHECK con ALTER TABLE:
-- se reconstruye la tabla (crear nueva, copiar, borrar vieja, renombrar). Unica excepcion de la guardia, ADR-013.
-- Las vistas que leen jugadorPartido se borran antes: si no, el RENAME falla al revalidarlas contra una tabla
-- que ya no existe. views.sql las vuelve a crear despues de migrar.
DROP VIEW IF EXISTS v_partidos_resumen;
DROP VIEW IF EXISTS v_totales_equipo_partido;
DROP VIEW IF EXISTS v_lideres_club;
DROP VIEW IF EXISTS v_boxscore_completo;
DROP VIEW IF EXISTS v_jugador_totales_temporada;

CREATE TABLE jugadorPartido_nueva (
    idJugador integer NOT NULL,
    idPartido integer NOT NULL,
    idClub integer NOT NULL,
    minutosJugados real NOT NULL DEFAULT 0 CHECK(
        minutosJugados BETWEEN 0 AND 50
    ),
    puntos integer NOT NULL DEFAULT 0 CHECK(puntos >= 0),
    T2C integer NOT NULL DEFAULT 0 CHECK(T2C >= 0),
    T2L integer NOT NULL DEFAULT 0 CHECK(T2L >= 0),
    T3C integer NOT NULL DEFAULT 0 CHECK(T3C >= 0),
    T3L integer NOT NULL DEFAULT 0 CHECK(T3L >= 0),
    T1C integer NOT NULL DEFAULT 0 CHECK(T1C >= 0),
    T1L integer NOT NULL DEFAULT 0 CHECK(T1L >= 0),
    rebotesDef integer NOT NULL DEFAULT 0 CHECK(rebotesDef >= 0),
    rebotesOf integer NOT NULL DEFAULT 0 CHECK(rebotesOf >= 0),
    asistencias integer NOT NULL DEFAULT 0 CHECK(asistencias >= 0),
    recuperos integer NOT NULL DEFAULT 0 CHECK(recuperos >= 0),
    perdidas integer NOT NULL DEFAULT 0 CHECK(perdidas >= 0),
    taponesRecibidos integer NOT NULL DEFAULT 0 CHECK(taponesRecibidos >= 0),
    taponesRealizados integer NOT NULL DEFAULT 0 CHECK(taponesRealizados >= 0),
    faltasRecibidas integer NOT NULL DEFAULT 0 CHECK(faltasRecibidas >= 0),
    faltasCometidas integer NOT NULL DEFAULT 0 CHECK(faltasCometidas >= 0),
    sync_id text NULL,
    updated_at text NULL,
    deleted_at text NULL,
    CHECK(T2C <= T2L),
    CHECK(T3C <= T3L),
    CHECK(T1C <= T1L),
    PRIMARY KEY (idJugador, idPartido),
    FOREIGN KEY (idJugador) REFERENCES jugador (idJugador) ON DELETE RESTRICT ON UPDATE RESTRICT,
    FOREIGN KEY (idPartido) REFERENCES partido (idPartido) ON DELETE RESTRICT ON UPDATE RESTRICT,
    FOREIGN KEY (idClub) REFERENCES club (idClub) ON DELETE RESTRICT ON UPDATE RESTRICT
) STRICT;

INSERT INTO jugadorPartido_nueva (
    idJugador, idPartido, idClub, minutosJugados, puntos, T2C, T2L, T3C, T3L, T1C, T1L,
    rebotesDef, rebotesOf, asistencias, recuperos, perdidas, taponesRecibidos, taponesRealizados,
    faltasRecibidas, faltasCometidas, sync_id, updated_at, deleted_at
)
SELECT
    idJugador, idPartido, idClub, minutosJugados, puntos, T2C, T2L, T3C, T3L, T1C, T1L,
    rebotesDef, rebotesOf, asistencias, recuperos, perdidas, taponesRecibidos, taponesRealizados,
    faltasRecibidas, faltasCometidas, sync_id, updated_at, deleted_at
FROM jugadorPartido;

DROP TABLE jugadorPartido;
ALTER TABLE jugadorPartido_nueva RENAME TO jugadorPartido;
CREATE UNIQUE INDEX IF NOT EXISTS uq_jugadorPartido_sync_id ON jugadorPartido (sync_id);
