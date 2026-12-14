-- US-231 / ADR-012: preparacion local-first para sincronizacion futura.
-- Agrega metadatos tecnicos (sync_id, updated_at, deleted_at) a las 8 tablas del primer
-- agregado sincronizable (club, jugador, competencia, categoria, partido, partidoCuarto,
-- jugadorPartido, estadisticaEquipoPartido), realiza backfill de sync_id y updated_at
-- sobre filas existentes sin tocar PK/FK ni datos de negocio, y crea sync_outbox y sync_estado.
-- yoyo-migrations envuelve cada migracion en su propia transaccion, por eso no lleva BEGIN/COMMIT.

-- 1. Tabla club
ALTER TABLE club ADD COLUMN sync_id text NULL;
ALTER TABLE club ADD COLUMN updated_at text NULL;
ALTER TABLE club ADD COLUMN deleted_at text NULL;
UPDATE club
SET sync_id = lower(
        hex(randomblob(4)) || '-' ||
        hex(randomblob(2)) || '-4' ||
        substr(hex(randomblob(2)), 2) || '-' ||
        substr('89ab', abs(random()) % 4 + 1, 1) ||
        substr(hex(randomblob(2)), 2) || '-' ||
        hex(randomblob(6))
    ),
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
WHERE sync_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_club_sync_id ON club (sync_id);

-- 2. Tabla jugador
ALTER TABLE jugador ADD COLUMN sync_id text NULL;
ALTER TABLE jugador ADD COLUMN updated_at text NULL;
ALTER TABLE jugador ADD COLUMN deleted_at text NULL;
UPDATE jugador
SET sync_id = lower(
        hex(randomblob(4)) || '-' ||
        hex(randomblob(2)) || '-4' ||
        substr(hex(randomblob(2)), 2) || '-' ||
        substr('89ab', abs(random()) % 4 + 1, 1) ||
        substr(hex(randomblob(2)), 2) || '-' ||
        hex(randomblob(6))
    ),
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
WHERE sync_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_jugador_sync_id ON jugador (sync_id);

-- 3. Tabla competencia
ALTER TABLE competencia ADD COLUMN sync_id text NULL;
ALTER TABLE competencia ADD COLUMN updated_at text NULL;
ALTER TABLE competencia ADD COLUMN deleted_at text NULL;
UPDATE competencia
SET sync_id = lower(
        hex(randomblob(4)) || '-' ||
        hex(randomblob(2)) || '-4' ||
        substr(hex(randomblob(2)), 2) || '-' ||
        substr('89ab', abs(random()) % 4 + 1, 1) ||
        substr(hex(randomblob(2)), 2) || '-' ||
        hex(randomblob(6))
    ),
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
WHERE sync_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_competencia_sync_id ON competencia (sync_id);

-- 4. Tabla categoria
ALTER TABLE categoria ADD COLUMN sync_id text NULL;
ALTER TABLE categoria ADD COLUMN updated_at text NULL;
ALTER TABLE categoria ADD COLUMN deleted_at text NULL;
UPDATE categoria
SET sync_id = lower(
        hex(randomblob(4)) || '-' ||
        hex(randomblob(2)) || '-4' ||
        substr(hex(randomblob(2)), 2) || '-' ||
        substr('89ab', abs(random()) % 4 + 1, 1) ||
        substr(hex(randomblob(2)), 2) || '-' ||
        hex(randomblob(6))
    ),
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
WHERE sync_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_categoria_sync_id ON categoria (sync_id);

-- 5. Tabla partido
ALTER TABLE partido ADD COLUMN sync_id text NULL;
ALTER TABLE partido ADD COLUMN updated_at text NULL;
ALTER TABLE partido ADD COLUMN deleted_at text NULL;
UPDATE partido
SET sync_id = lower(
        hex(randomblob(4)) || '-' ||
        hex(randomblob(2)) || '-4' ||
        substr(hex(randomblob(2)), 2) || '-' ||
        substr('89ab', abs(random()) % 4 + 1, 1) ||
        substr(hex(randomblob(2)), 2) || '-' ||
        hex(randomblob(6))
    ),
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
WHERE sync_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_partido_sync_id ON partido (sync_id);

-- 6. Tabla partidoCuarto
ALTER TABLE partidoCuarto ADD COLUMN sync_id text NULL;
ALTER TABLE partidoCuarto ADD COLUMN updated_at text NULL;
ALTER TABLE partidoCuarto ADD COLUMN deleted_at text NULL;
UPDATE partidoCuarto
SET sync_id = lower(
        hex(randomblob(4)) || '-' ||
        hex(randomblob(2)) || '-4' ||
        substr(hex(randomblob(2)), 2) || '-' ||
        substr('89ab', abs(random()) % 4 + 1, 1) ||
        substr(hex(randomblob(2)), 2) || '-' ||
        hex(randomblob(6))
    ),
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
WHERE sync_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_partidoCuarto_sync_id ON partidoCuarto (sync_id);

-- 7. Tabla jugadorPartido
ALTER TABLE jugadorPartido ADD COLUMN sync_id text NULL;
ALTER TABLE jugadorPartido ADD COLUMN updated_at text NULL;
ALTER TABLE jugadorPartido ADD COLUMN deleted_at text NULL;
UPDATE jugadorPartido
SET sync_id = lower(
        hex(randomblob(4)) || '-' ||
        hex(randomblob(2)) || '-4' ||
        substr(hex(randomblob(2)), 2) || '-' ||
        substr('89ab', abs(random()) % 4 + 1, 1) ||
        substr(hex(randomblob(2)), 2) || '-' ||
        hex(randomblob(6))
    ),
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
WHERE sync_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_jugadorPartido_sync_id ON jugadorPartido (sync_id);

-- 8. Tabla estadisticaEquipoPartido
ALTER TABLE estadisticaEquipoPartido ADD COLUMN sync_id text NULL;
ALTER TABLE estadisticaEquipoPartido ADD COLUMN updated_at text NULL;
ALTER TABLE estadisticaEquipoPartido ADD COLUMN deleted_at text NULL;
UPDATE estadisticaEquipoPartido
SET sync_id = lower(
        hex(randomblob(4)) || '-' ||
        hex(randomblob(2)) || '-4' ||
        substr(hex(randomblob(2)), 2) || '-' ||
        substr('89ab', abs(random()) % 4 + 1, 1) ||
        substr(hex(randomblob(2)), 2) || '-' ||
        hex(randomblob(6))
    ),
    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
WHERE sync_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_estadisticaEquipoPartido_sync_id ON estadisticaEquipoPartido (sync_id);

-- 9. Cola transaccional local de cambios pendientes de sincronizar (ADR-012)
CREATE TABLE IF NOT EXISTS sync_outbox (
    id integer PRIMARY KEY AUTOINCREMENT,
    tabla text NOT NULL,
    sync_id text NOT NULL,
    operacion text NOT NULL CHECK (operacion IN ('UPSERT', 'DELETE')),
    creado_en text NOT NULL,
    enviado_en text NULL
) STRICT;

CREATE INDEX IF NOT EXISTS ix_sync_outbox_pendientes
ON sync_outbox (enviado_en, id);

-- 10. Estado y cursor local de sincronizacion (ADR-012)
CREATE TABLE IF NOT EXISTS sync_estado (
    clave text PRIMARY KEY,
    valor text NOT NULL,
    actualizado_en text NOT NULL
) STRICT;
