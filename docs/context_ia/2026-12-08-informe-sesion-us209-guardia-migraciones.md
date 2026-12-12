# Informe de sesión — US-209: guardia de migraciones en el CI (2026-12-08)

Rama: `feature/guardia-migraciones-ci`. Depende de la US-204 (ya mergeada).

## Por qué

La regla de la sección 3 del PRD (migraciones solo aditivas e inmutables una vez en la rama base)
dependía de que alguien la viera en la revisión. Ahora la controla el CI y la PR queda en rojo.

## Decisiones (de Nico: "voy con tus recomendaciones")

- **A:** regex sobre el SQL sin comentarios ni strings, y solo al inicio de cada sentencia (el
  `ON DELETE CASCADE` de la `0001` no cuenta). Sin dependencias nuevas (`sqlparse` descartado).
- **B:** todo `UPDATE` prohibido por ahora; la US-231 suma la excepción del backfill de `sync_id`.
- **C:** job propio `guardia-migraciones`, incluido en `ci-ok` y en el resumen de la PR.
- **D:** ejemplos como strings dentro del test, sin archivos de fixture.

## Qué cambió

- `tests/unit/test_migraciones_permitidas.py` (AC1): `sentencias_prohibidas(sql)` y tests que
  recorren las migraciones reales y ejemplos prohibidos y permitidos. Avisa archivo y línea.
- `.github/workflows/MainAction.yml` (AC2): job `guardia-migraciones` con
  `git diff --name-status --diff-filter=MDR origin/<base> HEAD` sobre la carpeta de migraciones.
- `.github/scripts/resumen_pr.py`: nombre del job nuevo en el semáforo del resumen.
- `docs/info_modulo/12-como-agregar-una-migracion.md` (AC3): sección 5, "Guardia del CI".
- PRD: ruta real de la carpeta en la US-209, detalle de los AC y nota en la US-231.

## Verificación

- Suite completa, ruff y actionlint en verde (sobre una copia del repo).
- Una `0002` de prueba con `ALTER TABLE club DROP COLUMN` hizo fallar el test con
  `0002_prueba.sql:4`.
- El `git diff` del AC2, simulado en un repo de prueba: agregar una migración da verde; editar o
  renombrar la `0001` da rojo.
- Pendiente: ver el job en rojo en un PR real que edite la `0001` (Testing Mínimo del PRD).
