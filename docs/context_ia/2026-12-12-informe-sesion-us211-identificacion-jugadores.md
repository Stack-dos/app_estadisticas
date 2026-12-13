# Informe de sesión — US-211: identificación de jugadores por nombre dentro del club (2026-12-12)

Rama: `feature/identificacion-jugadores`, sale de `main` (no depende de las US-206 ni US-210). Nico
pidió que Claude la hiciera completa.

## Por qué

Los archivos de la CAB no traen DNI: solo `APELLIDOS, NOMBRES`. Antes de importar una lista
(US-212) o una planilla (US-216) hay que saber, para cada nombre, si es un jugador que el club ya
tiene, uno nuevo o un caso dudoso. Sin esto, cada importación duplicaría jugadores.

## Decisiones

- **A. Qué es "jugador del club":** algún vínculo (vigente o cerrado) o alguna lista del club,
  salvo que hoy tenga vínculo vigente con otro club. Las listas solo suman a quien se fue, porque
  para agregar a alguien a una lista hace falta un vínculo vigente con ese club.
- **B. Un método nuevo en el repositorio** (`listar_conocidos_del_club`), con una sola consulta
  `EXISTS`, en vez de cambiar `buscar_por_club`, que usan otros casos de uso con el significado
  "plantel actual".
- **C. API por listado** (`identificar(nombres, id_club)`): una consulta por listado, no una por
  nombre.
- **D. `Nuevo` y `Ambiguo` traen el nombre y el apellido separados**: la US-212 da de alta con
  eso.
- **E. Apellido y nombre se comparan por separado**: la clave es `apellido|nombre`, normalizada.
- **F. Un nombre sin la coma da `DatoInvalidoError`**: con el formato de la CAB no debería pasar,
  y adivinar qué parte es el apellido podría emparejar mal.

## Qué cambió

- `src/dominio/repositorios/jugador_repositorio.py` y
  `src/infraestructura/repositorios/sqlite_jugador_repositorio.py`: `listar_conocidos_del_club`.
- `src/aplicacion/servicios/identificador_jugadores.py`: `IdentificadorJugadores`, `Existente`,
  `Nuevo`, `Ambiguo`, `separar_nombre`.
- `tests/unit/test_identificador_jugadores.py` y un test en
  `tests/integration/test_repositorios_jugador.py`.
- PRD: estado y "Cómo quedó" de la US-211.

## Verificación

- Suite completa (1117 passed), ruff y mypy en verde, sobre una copia del repo.

## Pendiente

- `CargarPartidoUseCase._clave_nombre` (US-113) hace una comparación parecida pero solo contra el
  plantel vigente y sin colapsar espacios internos. Conviene que la US-216 use este servicio y
  borre esa función.
- La US-212 tiene que decidir qué muestra para un `Ambiguo`, y qué hace con un `Existente` que hoy
  no tiene vínculo vigente (hay que volver a vincularlo antes de sumarlo a la lista).
- Un nombre cargado a mano con un solo apellido (`Pérez`) no coincide con el de la CAB
  (`PÉREZ GARCÍA`): da `Nuevo`. Se resolvería con coincidencia parcial, que hoy no está.
