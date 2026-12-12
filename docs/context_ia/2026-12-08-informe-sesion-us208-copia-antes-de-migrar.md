# Informe de sesión — US-208: copia de la base antes de migrar y bloqueo de bases más nuevas (2026-12-08)

Rama: `feature/copia-base-previa`. Depende de la US-204 (migraciones con yoyo).

## Por qué

La US-204 aplica las migraciones al abrir la app, pero quedaban dos riesgos:

- una migración que corre bien y deja los datos mal, sin una copia para volver atrás;
- una versión vieja de la app abriendo una base que ya migró una versión más nueva. yoyo solo mira
  lo que le falta a la base, así que ignoraba las migraciones desconocidas y la app abría igual.

## Decisiones (de Nico, aceptó las recomendadas)

- **D1 = a:** `crear_copia(conexion, destino)` mantiene la firma del plan; `aplicar_migraciones`
  abre una conexión corta para copiar.
- **D2 = a:** una base vacía (instalación nueva) no se copia.
- **D3 = a:** la copia se hace antes de cualquier escritura, incluido el marcado de la `0001`.
- **D4 = a:** las migraciones aplicadas se leen con `sqlite3` de `_yoyo_migration`, no con la API
  de yoyo.
- **D5 = a:** se usa `MigracionError` con un mensaje para el usuario; la UI ya lo muestra.
- **D6:** nombre con microsegundos (`AAAAMMDD-HHMMSS-ffffff`), así dos arranques en el mismo segundo
  no chocan. Cambia el formato del AC1, que se actualizó en el PRD.
- **Rotación por nombre**, no por fecha de modificación. Si no puede borrar una copia vieja, avisa y
  sigue.

## Qué cambió

- **`config/rutas.py`:** `BACKUPS_DIR`. No crea la carpeta al importar.
- **`persistencia/backup_service.py` (nuevo):**
  - `crear_copia` con `VACUUM INTO ?`: la ruta va como parámetro, así una comilla en la ruta no
    rompe el SQL;
  - `borrar_copias_viejas`;
  - las constantes del prefijo y de las 5 copias.
- **`persistencia/migraciones.py`:**
  - `_leer_migraciones_aplicadas`, `_verificar_que_no_es_mas_nueva` y `_copiar_antes_de_migrar`;
  - `aplicar_migraciones` recibe `backups_dir`. Antes de `get_backend` calcula las aplicadas una
    sola vez y las usa para los dos chequeos.
- **`tests/conftest.py`:** fixture `autouse` `backups_en_carpeta_temporal`. Sin ella,
  `test_migraciones.py` escribía copias en `~/.statspro/backups/` real.
- **Sin cambios de esquema.**
- **Docs:**
  - PRD (US-208: estado, AC1 y cómo quedó);
  - ADR-008 (actualización: `VACUUM INTO` y la única copia automática);
  - guía `12-como-agregar-una-migracion.md`;
  - RUNBOOK (dónde están las copias, errores al abrir y cómo volver a la base de antes).

## Lo que se aprendió en el camino

- **`VACUUM INTO` sobre un archivo que ya existe:** si es una base, da `OperationalError`; si es
  otro archivo, `DatabaseError`; si está vacío, lo usa. Por eso se atrapa `sqlite3.Error`.
- **Cuándo escribe yoyo:** `get_backend` escribe solo si faltan sus tablas (crea `yoyo_lock`). En
  una base que ya usa yoyo, el que cambia los bytes es `lock()`. Se comprobó con una prueba de
  mutación: con el chequeo de "base más nueva" movido dentro del `lock()`, el test del SHA-256 falla.

## Cómo se verificó

- En una copia del repo, nunca sobre la base ni el `.venv` reales: la suite completa, `ruff check`,
  `ruff format --check` y `mypy`. El hash de `~/.statspro/estadisticas.db` no cambió, y
  `~/.statspro/backups/` no se creó.

## Pendiente

- Probar el binario de `flet build` con una base v1.0.0 real (como el AC6 de la US-204).
- PR de la rama.
