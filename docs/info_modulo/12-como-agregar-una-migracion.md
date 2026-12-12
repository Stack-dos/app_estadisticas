# 12. Cómo agregar una migración de base de datos

A partir de la `v1.0.0` (US-204, [ADR-004](../adr/ADR-004-versionado-db.md)) hay usuarios con datos reales en `~/.statspro/estadisticas.db`. **Una versión nueva nunca puede hacerles perder datos**, y tampoco se borra/recrea la base local en desarrollo para probar cambios de tablas.

Las tablas evolucionan exclusivamente mediante archivos `.sql` numerados en:

```text
src/infraestructura/persistencia/sql/migrations/
```

El motor (`src/infraestructura/persistencia/migraciones.py`) usa **`yoyo-migrations`** desde su API Python y aplica las migraciones pendientes automáticamente al abrir la app, una sola vez cada una y en orden.

---

## 1. Reglas obligatorias (migraciones aditivas)

| Permitido | Prohibido |
| --- | --- |
| `CREATE TABLE IF NOT EXISTS ...` | `DROP TABLE` / `DROP COLUMN` |
| `CREATE INDEX IF NOT EXISTS ...` | `ALTER TABLE ... RENAME ...` |
| `ALTER TABLE ... ADD COLUMN ...` que acepte `NULL` o tenga `DEFAULT` | `DELETE` o `UPDATE` de datos de negocio |
| `INSERT` de datos de referencia nuevos | Reconstruir tablas para cambiar tipos o restricciones |
| Backfills técnicos explícitos aprobados por ADR/US (ej. `sync_id` en US-231) | **Editar o borrar una migración que ya está en `main`** |

Notas importantes:
- **SQLite no permite** `ALTER TABLE ... ADD COLUMN` con `PRIMARY KEY`, `UNIQUE` ni `NOT NULL` sin `DEFAULT`.
- **Inmutabilidad:** si una migración ya mergeada en `main` tuvo un error o quedó incompleta, se corrige agregando una **nueva migración** (`0003_...sql`), nunca editando la anterior.
- **Sin `BEGIN TRANSACTION;` / `COMMIT;`:** `yoyo-migrations` ya envuelve cada archivo `.sql` en su propia transacción. Incluir `BEGIN` o `COMMIT` hace fallar a SQLite (`cannot start a transaction within a transaction`).
- **El código debe tolerar filas viejas:** cualquier columna nueva tendrá `NULL` o su `DEFAULT` en registros creados antes de la migración.

---

## 2. Paso a paso para crear una migración

1. **Elegir el siguiente número correlativo** de 4 dígitos en `src/infraestructura/persistencia/sql/migrations/`:
   ```text
   0001_base_v1_0_0.sql
   0002_descripcion_corta.sql
   0003_otra_descripcion.sql
   ```
   Usá minúsculas, guiones bajos y un nombre descriptivo (sin espacios ni tildes).

2. **Escribir SQL aditivo y limpio:**
   ```sql
   -- US-XXX: agrega columna opcional de notas al club
   ALTER TABLE club ADD COLUMN notas text NULL;
   ```
   O una tabla nueva:
   ```sql
   -- US-XXX: tabla de ejemplo
   CREATE TABLE IF NOT EXISTS ejemplo (
       idEjemplo integer PRIMARY KEY AUTOINCREMENT,
       nombre text NOT NULL
   ) STRICT;
   ```

3. **¿Y las vistas (`views.sql`)?**
   - Las vistas **no guardan datos** y `src/infraestructura/persistencia/sql/views.sql` se recrea en cada arranque *después* de aplicar las migraciones.
   - Si modificás una vista, solo podés referenciar columnas que ya existan por migración, y debés actualizar a sus consumidores y tests.

---

## 3. Cómo probar tu migración

1. **Test de integración contra base `v1.0.0` con datos:**
   - Tomá como referencia `tests/integration/test_migraciones.py`: armá una DB con `0001_base_v1_0_0.sql` + `seed.sql` (sin tablas de `yoyo`), corré `aplicar_migraciones(...)` y verificá que:
     - Todas las filas previas siguen intactas.
     - La tabla o columna nueva existe con el `DEFAULT` o `NULL` esperado.
     - Re-ejecutar `aplicar_migraciones(...)` devuelve `[]` (idempotencia).
   - Migrar una base con datos **crea una copia** en `backups_dir`. En los tests no hace falta pasarla: el fixture `autouse` `backups_en_carpeta_temporal` de `tests/conftest.py` la manda a una carpeta temporal, así ningún test escribe en `~/.statspro/backups/`.
2. **Suite completa local:**
   ```bash
   uv run pytest
   uv run ruff check .
   uv run mypy src
   ```

---

## 4. Cómo funciona el arranque de la app

Al abrir StatsPro (`src/infraestructura/ui/flet/app.py` → `SQLiteManager.inicializar_schema()`):

0. **Antes de escribir nada** (US-208), se lee la base con `sqlite3`, sin yoyo: armar el backend de yoyo y su `lock()` ya escriben en el archivo.
   - Si tiene migraciones aplicadas que esta versión **no trae** (la migró una versión más nueva), la app no abre, pide instalar la última versión y **no toca el archivo**.
   - Si tiene datos y hay migraciones pendientes, se copia a `~/.statspro/backups/antes-de-migrar-AAAAMMDD-HHMMSS-ffffff.db` y se borran las copias de este tipo más allá de las últimas 5. Si la copia falla, no se migra y la app no abre. Una base nueva no se copia.
1. Si la base es **nueva/vacía**, `yoyo` ejecuta todas las migraciones desde `0001_base_v1_0_0`.
2. Si la base es una **instalación de `v1.0.0`** (tiene las 15 tablas base pero no `_yoyo_migration`), se marca `0001_base_v1_0_0` como aplicada **sin ejecutarla** y solo corren las migraciones `0002+`.
3. Si la base ya está **al día**, no se ejecuta nada.
4. Si una migración **falla**, su transacción se revierte completa, el error queda en `~/.statspro/logs/app.log` y la app muestra un mensaje claro sin abrirse (para no operar sobre una base a medio migrar).
5. Después de migrar, se ejecuta `views.sql`.

> **Nota sobre CI (US-209):** el guardia automático que valida en cada PR que no existan sentencias destructivas ni ediciones sobre migraciones ya en `main` se incorpora en la US-209.
