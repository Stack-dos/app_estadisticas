-- US-233: datos de la planilla que antes se descartaban. Migracion aditiva: en los partidos ya cargados quedan
-- en NULL, que significa "el archivo no lo traia" (no es cero).
-- yoyo-migrations envuelve cada migracion en su propia transaccion, por eso no lleva BEGIN/COMMIT.

-- Texto y no numero: en basquet el 0 y el 00 son dos dorsales distintos.
ALTER TABLE jugadorPartido ADD COLUMN dorsal text NULL CHECK (dorsal <> '' AND dorsal NOT GLOB '*[^0-9]*');
ALTER TABLE jugadorPartido ADD COLUMN titular integer NULL CHECK (titular IN (0, 1));
-- Sin CHECK de signo: las dos pueden ser negativas.
ALTER TABLE jugadorPartido ADD COLUMN valoracion integer NULL;
ALTER TABLE jugadorPartido ADD COLUMN masMenos integer NULL;
