# ADR-013: Reconstrucción de tablas en migraciones

- **Estado**: Aprobado
- **Fecha**: 2026-12-20

## Contexto

ADR-004 y la guardia de la US-209 permiten solo migraciones aditivas: nada de `DROP TABLE` ni
`ALTER TABLE ... RENAME`. La revisión del 2026-12-20 (F10, issue #136) encontró dos problemas que no
se resuelven agregando:

- El tope de minutos por jugador está en un `CHECK (minutosJugados BETWEEN 0 AND 48)` de
  `jugadorPartido`. Con dos prórrogas un jugador puede jugar 50 y el partido se rechaza.
- SQLite no permite cambiar un `CHECK` con `ALTER TABLE`. La única forma es reconstruir la tabla.

Los índices `UNIQUE` que pide la misma issue (partido e inscripción repetidos) sí son aditivos.

## Alternativas Consideradas

- **Reconstruir la tabla:** crear `jugadorPartido_nueva` con el `CHECK` nuevo, copiar todas las filas,
  borrar la vieja y renombrar. Es el procedimiento que documenta SQLite. Corre dentro de la
  transacción de yoyo: si algo falla, no queda nada a medias, y antes de migrar ya existe la copia
  de la US-208.
- **Editar el esquema con `PRAGMA writable_schema`:** cambia el texto del `CHECK` sin copiar datos,
  pero si el texto queda mal la base queda corrupta. Descartada.
- **Dejar el `CHECK` y validar solo en la entidad:** no cambia nada. El `CHECK` seguiría rechazando
  los 50 minutos.
- **Tope variable (40 + 5 por prórroga):** es más exacto, pero el tope depende del partido, no del
  jugador, y un `CHECK` no lo puede expresar. Se eligió un tope fijo de 50.

## Decisión Tomada

Se permite **una** excepción a la regla aditiva: reconstruir una tabla completa para cambiar un
`CHECK` o un tipo, cuando una issue o US aprobada lo pida. La migración tiene que traer juntas las
tres piezas:

1. `CREATE TABLE X_nueva (...)` con el esquema nuevo, metadatos de sync incluidos.
2. `INSERT INTO X_nueva (...) SELECT ... FROM X`, con todas las columnas.
3. `DROP TABLE X;` y `ALTER TABLE X_nueva RENAME TO X;`.

Antes se borran las vistas que leen `X` (`views.sql` las recrea después de migrar) y al final se
recrean los índices de `X`. La guardia (`tests/unit/test_migraciones_permitidas.py`) acepta el
`DROP` y el `RENAME` solo si encuentra las tres piezas para la misma tabla en el mismo archivo.

Primera aplicación: `0003_unicos_y_tope_minutos.sql`, con tope de 50 minutos (40 de juego + dos
prórrogas de 5) en el `CHECK` y en `JugadorPartido`.

## Ventajas y Desventajas

### Ventajas

- Permite corregir restricciones mal elegidas sin perder datos.
- La guardia sigue frenando un `DROP TABLE` suelto o una copia que falta.

### Desventajas

- La guardia no puede comprobar que el `SELECT` copie todas las columnas: eso queda en la revisión
  y en un test de integración que compare las filas antes y después.
- Copiar una tabla grande tarda. Con los volúmenes de un entrenador (cientos de filas) no se nota.
- Una base nueva crea `jugadorPartido` con el tope de 48 en la 0001 y lo reconstruye en la 0003.
  Es trabajo de más, pero mantiene la 0001 inmutable.
