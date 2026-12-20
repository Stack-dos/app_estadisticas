# Informe de sesión — US-212: caso de uso para importar una lista de buena fe (2026-12-19)

Rama: `feature/importar-lista-buena-fe`, sale de `main`.

## Por qué

Con los lectores de Excel (US-206) y PDF (US-210) y el `IdentificadorJugadores` (US-211) ya en `main`,
faltaba el caso de uso que simula (`preview`) y ejecuta (`confirmar`) la carga de una lista de buena fe
en la base sin acoplar esa lógica a la pantalla de la US-213.

## Decisiones

- **A. Reutilización de casos de uso existentes:** `ImportarListaBuenaFeUseCase` delega en
  `CrearClubUseCase` (con `idUsuario=None` para clubes nuevos sin vínculo con el usuario),
  `HabilitarCategoriaEnCompetenciaUseCase`, `InscribirClubEnCompetenciaUseCase`,
  `RegistrarJugadorUseCase`, `VincularJugadorAClubUseCase` y `AgregarJugadorAListaBuenaFeUseCase`.
- **B. Club sugerido con override opcional:** por defecto se busca `listado.club` (sin distinguir
  mayúsculas ni tildes), y si no existe se crea al confirmar. Se acepta además `id_club: int | None`
  para que la US-213 pueda importar directo sobre un club elegido en pantalla aunque el título de la
  CAB lo abrevie distinto.
- **C. Revinculación automática de existentes sin vínculo vigente:** como `listar_conocidos_del_club`
  incluye jugadores con vínculo cerrado y `AgregarJugadorAListaBuenaFeUseCase` exige vínculo vigente,
  `preview()` marca `requiere_revincular=True` y `confirmar()` los revincula con `fecha_presentacion`
  (validando superposición de fechas antes de escribir nada).
- **D. Ambiguos con contexto para la UI:** `JugadorAmbiguoImportacionDTO` se indexa por su posición en
  `listado.nombres` (`indice`) y cada `CandidatoAmbiguoDTO` informa `jugador`, `ya_en_lista` y
  `tiene_vinculo_vigente`. `confirmar()` recibe `resoluciones_ambiguos: Mapping[int, int | None]`
  (`None` = "es otro jugador") y falla con `DatoInvalidoError` sin persistir nada si falta alguna
  elección o si el `idJugador` no está entre los candidatos.
- **E. Idempotencia y ausentes:** los jugadores ya presentes en la lista se omiten sin error; los
  nombres repetidos en el mismo archivo se deduplican; quienes estaban en la lista y no vienen en el
  archivo nunca se quitan y se informan en `ausentes_en_archivo`.

## Qué cambió

- `src/aplicacion/dtos/ingest_dto.py`: DTOs inmutables para la vista previa y el resultado
  (`PreviewImportacionListaDTO`, `ResultadoImportacionListaDTO`, `JugadorNuevoImportacionDTO`,
  `JugadorExistenteImportacionDTO`, `JugadorAmbiguoImportacionDTO`, `CandidatoAmbiguoDTO`).
- `src/aplicacion/casos_uso/importar_lista_buena_fe.py`: `ImportarListaBuenaFeUseCase` con `preview()`
  y `confirmar()`.
- `tests/integration/test_importar_lista_buena_fe.py`: 12 tests de integración sobre SQLite en memoria
  con los fixtures reales de Excel y PDF.
- `docs/plan_desarrollo_detallado.md`: estado y "Cómo quedó" de la US-212.

## Verificación

- Suite completa: 1179 passed (12 nuevos en `test_importar_lista_buena_fe.py`, 91.56% de cobertura
  combinada en los archivos tocados).
- `ruff check`, `ruff format --check` y `mypy src` en verde.
- `graphify update .` ejecutado.

## Próximo paso

- Hacer commit, push y abrir PR de `feature/importar-lista-buena-fe` hacia `main` (cierra #92).
- Luego avanzar con la US-213 (`ListaBuenaFeScreen` + cableado en `construir_dependencias` de `app.py`).
