# Casos de uso (capa de aplicación)

Esta guía describe los **18 casos de uso** de gestión y sesión que existen hoy en `src/aplicacion/casos_uso/` (los de autenticación, registro y login, están en la sección 7): qué DTO
recibe cada uno, qué DTO devuelve, qué excepciones puede lanzar y, sobre todo, **qué hace paso a
paso** dentro de `ejecutar()`.

Para el _por qué_ de esta capa (qué es un caso de uso, por qué son clases, qué es un DTO) ver
[US103 en Profundidad](../context_ia/2026-08-17-us103-explicada-en-profundidad.md). Esta guía es la
referencia práctica: "qué hace exactamente cada uno".

---

## 1. Dónde encaja un caso de uso

Un caso de uso es **una acción que el usuario puede pedir** ("registrar un jugador", "inscribir un
club en una competencia"). Es el único lugar donde viven las reglas de negocio: el endpoint de la API
no las conoce, y el repositorio solo sabe leer y guardar.

```mermaid
flowchart LR
    UI["Endpoint de la API<br/>(FastAPI)"] -->|"DTO de entrada"| UC["Caso de uso<br/>ejecutar()"]
    UC -->|"entidades de dominio"| REPO["Repositorio<br/>(interfaz ABC)"]
    REPO --> DB[("SQLite")]
    DB --> REPO
    REPO -->|"entidades de dominio"| UC
    UC -->|"DTO de salida<br/>o excepción de dominio"| UI
```

### Convenciones que cumplen los 17 casos de uso

| Convención                              | Qué significa en la práctica                                                                                                                                                                                                                                                                  |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Clase con `ejecutar()`**              | Cada caso de uso es una clase con un único método público, `ejecutar()`.                                                                                                                                                                                                                      |
| **Repositorios por constructor**        | Reciben la **interfaz** (`ClubRepositorio`, `JugadorRepositorio`…), nunca la clase SQLite concreta. Así se pueden testear con un repositorio falso (AC2 de la US-103).                                                                                                                        |
| **DTO de entrada y de salida**          | La interfaz nunca ve las entidades de dominio: entra un DTO y sale un DTO.                                                                                                                                    |
| **`None` = no se pudo guardar**         | Si el repositorio devuelve `None`, el caso de uso devuelve `None`. El repositorio ya dejó el detalle del error en el log.                                                                                                                                                                     |
| **Los listados nunca devuelven `None`** | Si no hay resultados devuelven `[]`, así la interfaz puede iterar sin chequear.                                                                                                                                                                                                                    |
| **Las excepciones de negocio suben**    | El caso de uso **no** las atrapa: sube hasta la API, que las traduce a una respuesta de error con `registrar_error` (sin traceback; ver la guía 15).                                                                                                                                                                    |
| **IDs de salida con `id_persistido`**   | Las entidades declaran su ID como `int \| None` (antes de guardarse no lo tienen) pero los DTOs de salida piden `int`. `id_persistido()` (en `src/utils.py`) devuelve el ID o lanza `RuntimeError` si un repositorio devolviera una entidad sin ID. Deja limpio a `mypy --strict`. |
| **Validación gratis al construir**      | Al construir una entidad (`Jugador(...)`, `Club(...)`) su `__post_init__` valida los tipos (`TypeError`, un bug del programa) y los valores (`DatoInvalidoError`, un error del usuario: nombre vacío o año imposible). Esta última es una `ErrorDeDominio`, así que la API la devuelve como mensaje.                                                                                                                                                               |

---

## 2. Resumen

| #   | Caso de uso                         | Archivo                         | Entra                           | Sale                            | Repositorios                                |
| --- | ----------------------------------- | ------------------------------- | ------------------------------- | ------------------------------- | ------------------------------------------- |
| 1   | `RegistrarJugadorUseCase`           | `registrar_jugador.py`          | `CrearJugadorDTO`               | `JugadorDTO \| None`            | `JugadorRepositorio`                        |
| 2   | `CrearClubUseCase`                  | `crear_club.py`                 | `CrearClubDTO`, `idUsuario: int` | `ClubDTO \| None`              | `ClubRepositorio`                           |
| 3   | `VincularJugadorAClubUseCase`       | `vincular_jugador_club.py`      | `VincularJugadorClubDTO`        | `VinculoDTO \| None`            | `JugadorRepositorio`, `ClubRepositorio`     |
| 4   | `CrearCompetenciaUseCase`           | `crear_competencia.py`          | `CrearCompetenciaDTO`           | `CompetenciaDTO \| None`        | `CompetenciaRepositorio`                    |
| 5   | `InscribirClubEnCompetenciaUseCase` | `inscribir_club_competencia.py` | `InscribirClubDTO`              | `InscripcionDTO \| None`        | `CompetenciaRepositorio`, `ClubRepositorio` |
| 6   | `ListarClubesUsuarioUseCase`        | `listar_clubes_usr.py`          | `idUsuario: int`                | `list[ClubDTO]`                 | `ClubRepositorio`                           |
| 7   | `ListarJugadoresClubUseCase`        | `listar_jugador_club.py`        | `idClub: int`                   | `list[JugadorDTO]`              | `JugadorRepositorio`                        |
| 8   | `ListarPartidosPorClubUseCase`      | `partidos_por_club.py`          | `idClub: int`                   | `list[PartidoResumenDTO]`       | `PartidoRepositorio`                        |
| 9   | `CambiarClubActivoUseCase`          | `cambiar_club_activo.py`        | `idUsuario: int`, `idClub: int` | `ClubDTO`                       | `ClubRepositorio`                           |
| 10  | `CrearCategoriaUseCase`              | `crear_categoria.py`            | `CrearCategoriaDTO`             | `CategoriaDTO \| None`         | `CompetenciaRepositorio`                    |
| 11  | `ListarCategoriasUseCase`            | `listar_categorias.py`          | _(nada)_                        | `list[CategoriaDTO]`          | `CompetenciaRepositorio`                    |
| 12  | `ListarCompetenciasUseCase`          | `listar_competencias.py`        | _(nada)_                        | `list[CompetenciaDTO]`        | `CompetenciaRepositorio`                    |
| 13  | `ListarInscripcionesClubUseCase`     | `listar_inscripciones_club.py`  | `idClub: int`                   | `list[InscripcionDTO]`        | `CompetenciaRepositorio`                    |
| 14  | `AgregarJugadorAListaBuenaFeUseCase` | `agregar_jugador_lista.py`      | `AgregarJugadorListaDTO`        | `JugadorEnListaDTO \| None`   | `CompetenciaRepositorio`, `JugadorRepositorio` |
| 15  | `ListarListaBuenaFeUseCase`          | `listar_lista_buena_fe.py`      | `idInscripcion: int`            | `list[JugadorDTO]`            | `CompetenciaRepositorio`, `JugadorRepositorio` |
| 16  | `DesvincularJugadorDeClubUseCase`    | `desvincular_jugador_club.py`   | `DesvincularJugadorDTO`         | `VinculoDTO \| None`          | `JugadorRepositorio`                        |
| 17  | `QuitarJugadorDeListaBuenaFeUseCase` | `quitar_jugador_lista.py`       | `QuitarJugadorListaDTO`         | `JugadorEnListaDTO \| None`   | `CompetenciaRepositorio`                    |
| 18  | `RestaurarSesionUseCase`             | `restaurar_sesion.py`           | _(nada: lee el archivo de sesión)_ | `None` (abre o no la sesión) | `UsuarioRepositorio` (+ `SesionAlmacen`, `CambiarClubActivoUseCase`, `SessionManager`) |

Los listados con un solo dato (6, 7, 8, 13 y 15) reciben un `int` suelto y no un DTO: armar una dataclass de
un campo sería sobre-ingeniería. Los listados 11 y 12 no reciben nada (devuelven todo lo que hay).

---

## 3. Detalle de cada caso de uso

### 3.1 `RegistrarJugadorUseCase`

Registra un jugador nuevo.

- **Constructor:** `RegistrarJugadorUseCase(jugador_repo: JugadorRepositorio)`
- **Entra:** `CrearJugadorDTO(nombre, apellido, anioNacimiento=None)`
- **Sale:** `JugadorDTO(nombre_completo, id, anioNacimiento)`, o `None` si no se pudo guardar
- **Lanza:** `DatoInvalidoError` / `TypeError` (desde la entidad)

**Paso a paso:**

1. **Arma la entidad** `Jugador(nombre, apellido, anioNacimiento)` con los datos del DTO. Su
   `__post_init__` valida los tipos y los valores: nombre y apellido no vacíos y, si se informa,
   año de nacimiento entre 1901 y el año actual (si no → `DatoInvalidoError`).
2. **Le pide al repositorio que la guarde** (`repo.guardar`). Hace el `INSERT` y devuelve el
   `Jugador` con su `idJugador` asignado.
3. **Si el repositorio devolvió `None`** (falló el `INSERT`), devuelve `None`.
4. **Arma el `JugadorDTO` de salida:** toma `nombre_completo` (propiedad calculada de la entidad, junta
   `nombre` + `apellido`) y copia `idJugador` como `id`.

---

### 3.2 `CrearClubUseCase`

Crea un club nuevo y vincula como entrenador al usuario que lo crea.

- **Constructor:** `CrearClubUseCase(repo: ClubRepositorio)`
- **Entra:** `CrearClubDTO(nombre)` y `idUsuario: int` (el usuario de la sesión, no un dato del formulario)
- **Sale:** `ClubDTO(idClub, nombre)`, o `None` si no se pudo guardar
- **Lanza:** `DatoInvalidoError` / `TypeError` (desde la entidad), `ClubYaExisteError`

**Paso a paso:**

1. **Arma la entidad** `Club(nombre=dto.nombre)`. Si el nombre está vacío (o solo espacios) → `DatoInvalidoError`.
2. **Busca si el nombre ya existe** (`repo.buscar_por_nombre`). Esa búsqueda es parcial (`LIKE '%x%'`),
   así que filtra por igualdad, sin distinguir mayúsculas: "atenas" choca con "Atenas", pero "Atenas
   del Sur" no. Si ya existe → `ClubYaExisteError`.
3. **Le pide al repositorio que lo guarde y lo vincule** (`repo.guardar_con_entrenador(club, id_usuario,
   rol=ROL_CREADOR)`, con `ROL_CREADOR = "principal"`). El repositorio hace los dos `INSERT` (`club` y
   `usuarioClub`) en **una sola transacción**: si el vínculo falla, el club tampoco queda guardado.
4. **Si el repositorio devolvió `None`**, devuelve `None`.
5. **Arma el `ClubDTO`** con `idClub` y `nombre` del club guardado.

!!! note "Fix de la US-106"
Hasta la US-106 este caso de uso no vinculaba el club al usuario, así que un club recién creado nunca
aparecía en `ListarClubesUsuarioUseCase` ni se podía elegir como activo. `club.nombre` es único en
toda la base (no por usuario). Los clubes rivales, sin vínculo, los crea la US-108 por otro camino
(`repo.guardar`).

---

### 3.3 `VincularJugadorAClubUseCase`

Vincula un jugador a un club (crea una fila del historial `jugadorClub`).

- **Constructor:** `VincularJugadorAClubUseCase(repo_jugador: JugadorRepositorio, repo_club: ClubRepositorio)`
- **Entra:** `VincularJugadorClubDTO(idJugador, idClub, fechaDesde)` (definido en `club_dto.py`)
- **Sale:** `VinculoDTO(idJugador, idClub, fechaDesde, fechaHasta)` (con `fechaHasta=None`: vínculo vigente), o `None` si no se pudo guardar
- **Lanza:** `JugadorNoEncontradoError`, `ClubNoEncontradoError`, `VinculoActivoExistenteError`, `VinculoSuperpuestoError`

**Paso a paso:**

1. **Busca el jugador** (`repo_jugador.buscar_por_id`). Si no existe → `JugadorNoEncontradoError`.
2. **Busca el club** (`repo_club.buscar_por_id`). Si no existe → `ClubNoEncontradoError`.
3. **Averigua si el jugador ya tiene un club activo** (`repo_jugador.club_activo`, que busca un vínculo
   con `fechaHasta IS NULL`). Si tiene uno → `VinculoActivoExistenteError`, indicando en qué club está.
   Esto cubre las dos reglas: no estar en dos clubes a la vez **ni en el mismo club dos veces**.
4. **Revisa que no se superponga con un vínculo anterior:** recorre el historial del jugador
   (`repo_jugador.historial_vinculos`) y, si algún vínculo ya cerrado terminó **después** de la fecha
   de inicio pedida → `VinculoSuperpuestoError`. Sirve para el cambio de club: primero se da de baja el
   vínculo viejo (caso 16) y el nuevo tiene que empezar el mismo día de la baja o después. (Las fechas son
   texto `AAAA-MM-DD`, así que compararlas como texto es compararlas cronológicamente.)
5. **Arma la entidad** `JugadorClub(fechaDesde, fechaHasta=None, idJugador, idClub)`. `fechaHasta=None`
   significa "vínculo vigente".
6. **La guarda** (`repo_jugador.link_to_club`); si devolvió `None` (falló el `INSERT`), devuelve `None`. Si no,
   arma el `VinculoDTO`.

---

### 3.4 `CrearCompetenciaUseCase`

Crea una competencia (ej. "Liga Provincial 2026").

- **Constructor:** `CrearCompetenciaUseCase(repo: CompetenciaRepositorio)`
- **Entra:** `CrearCompetenciaDTO(nombre, anio, tipo=None)`
- **Sale:** `CompetenciaDTO(idCompetencia, nombre, anio, tipo)`, o `None` si no se pudo guardar
- **Lanza:** `DatoInvalidoError` / `TypeError` (desde la entidad)

**Paso a paso:**

1. **Arma la entidad** `Competencia(nombre, anio, tipo)`. Su `__post_init__` valida los tipos, que el
   nombre no esté vacío y que el año sea válido (rechaza años `<= 1900` con `DatoInvalidoError`, el mismo
   criterio que el `CHECK(anio > 1900)` del schema).
2. **La guarda** (`repo.guardar_competencia`), que hace el `INSERT` y devuelve la `Competencia` con su
   `idCompetencia`.
3. **Si el repositorio devolvió `None`**, devuelve `None`.
4. **Arma el `CompetenciaDTO`** con los datos de la competencia guardada.

---

### 3.5 `InscribirClubEnCompetenciaUseCase`

Inscribe un club en una competencia y una categoría, y **genera automáticamente su lista de buena fe
vacía** (relación 1:1). Es el caso de uso con más reglas.

- **Constructor:** `InscribirClubEnCompetenciaUseCase(repo_competencia: CompetenciaRepositorio, repo_club: ClubRepositorio)`
- **Entra:** `InscribirClubDTO(idClub, idCategoria, idCompetencia, fechaPresentacion)`
- **Sale:** `InscripcionDTO(idInscripcion, idClub, idCategoria, idCompetencia, idListaBuenaFe)`, o `None`
  si no se pudo guardar
- **Lanza:** `ClubNoEncontradoError`, `CompetenciaNoEncontradaError`, `CategoriaNoEncontradaError`,
  `InscripcionDuplicadaError`, `DatoInvalidoError` (fecha de presentación vacía o que no es `AAAA-MM-DD`)

**Paso a paso:**

1. **Verifica que el club exista** (`repo_club.buscar_por_id`). Si no → `ClubNoEncontradoError`.
2. **Verifica que la competencia exista** (`repo_competencia.buscar_competencia_por_id`). Si no →
   `CompetenciaNoEncontradaError`.
3. **Verifica que la categoría exista:** trae todas (`obtener_categorias`) y busca la que tenga ese
   `idCategoria`. Si no está → `CategoriaNoEncontradaError`.
4. **Verifica que no esté ya inscripto:** trae las inscripciones del club
   (`obtener_inscripciones_por_club`) y busca alguna con la misma competencia **y** la misma categoría.
   Si la hay → `InscripcionDuplicadaError`.
5. **Arma la entidad** `Inscripcion(idClub, idCategoria, idCompetencia)`, todavía sin id.
6. **Guarda inscripción y lista juntas** (`repo_competencia.inscribir_con_lista(inscripcion, fechaPresentacion)`).
   Es **una sola transacción atómica** (AC5): se hace el `INSERT` de la inscripción, luego el de la
   lista de buena fe con el id recién generado, y recién ahí el `COMMIT`. Si cualquiera de los dos
   falla, se hace `ROLLBACK` de los dos y el repositorio devuelve `None`.
7. **Si devolvió `None`**, devuelve `None`.
8. **Arma el `InscripcionDTO`** con los ids de la inscripción guardada y el `idListaBuenaFe` de su lista
   (confirma que la lista se creó junto con la inscripción).

```mermaid
sequenceDiagram
    participant UC as InscribirClubEnCompetenciaUseCase
    participant RK as ClubRepositorio
    participant RC as CompetenciaRepositorio
    participant DB as SQLite

    UC->>RK: buscar_por_id del club
    RK-->>UC: Club o None
    UC->>RC: buscar_competencia_por_id
    RC-->>UC: Competencia o None
    UC->>RC: obtener_categorias
    RC-->>UC: lista de Categoria
    UC->>RC: obtener_inscripciones_por_club
    RC-->>UC: lista de Inscripcion
    Note over UC: si falla alguna regla, lanza la excepción y corta acá
    UC->>RC: inscribir_con_lista con la inscripción y la fecha
    RC->>DB: INSERT inscripcion
    RC->>DB: INSERT listaBuenaFe con el id nuevo
    alt ambos INSERT salen bien
        RC->>DB: COMMIT
        RC-->>UC: Inscripcion y ListaBuenaFe guardadas
    else falla cualquiera de los dos
        RC->>DB: ROLLBACK
        RC-->>UC: None
    end
```

!!! note "Por qué el duplicado se valida en el caso de uso"
La tabla `inscripcion` no tiene una restricción `UNIQUE (idClub, idCategoria, idCompetencia)`, así
que la base aceptaría la inscripción repetida. La regla se aplica acá.

---

### 3.6 `ListarClubesUsuarioUseCase`

Lista los clubes a los que pertenece un usuario.

- **Constructor:** `ListarClubesUsuarioUseCase(repo: ClubRepositorio)`
- **Entra:** `idUsuario: int`
- **Sale:** `list[ClubDTO]` (lista vacía si el usuario no pertenece a ningún club)
- **Lanza:** nada

**Paso a paso:**

1. **Le pide al repositorio los clubes del usuario** (`repo.buscar_por_id_usuario`), que hace un `JOIN`
   con la tabla `usuarioClub`.
2. **Si no hay resultados** (el repositorio devuelve `None`), devuelve `[]`.
3. **Convierte cada `Club` en un `ClubDTO(idClub, nombre)`** y devuelve la lista.

---

### 3.7 `ListarJugadoresClubUseCase`

Lista los jugadores de un club.

- **Constructor:** `ListarJugadoresClubUseCase(repo: JugadorRepositorio)`
- **Entra:** `idClub: int`
- **Sale:** `list[JugadorDTO]` (lista vacía si el club no tiene jugadores)
- **Lanza:** nada

**Paso a paso:**

1. **Le pide al repositorio los jugadores del club** (`repo.buscar_por_club`), que hace un `JOIN` entre
   `jugadorClub` y `jugador` **filtrando por vínculo vigente** (`fechaHasta IS NULL`). Si devuelve
   `None`, se toma como lista vacía.
2. **Convierte cada `Jugador` en un `JugadorDTO`:** junta `nombre` + `apellido` en `nombre_completo`,
   y copia `idJugador` como `id` y `anioNacimiento`.

!!! note "Solo jugadores actuales"
Un jugador cuyo vínculo con el club ya se cerró (tiene `fechaHasta`) **no** aparece en el listado.
El historial completo sigue guardado en la tabla `jugadorClub`.

---

### 3.8 `ListarPartidosPorClubUseCase`

Lista los partidos en los que participó un club, ya sea como local o como visitante.

- **Constructor:** `ListarPartidosPorClubUseCase(repo: PartidoRepositorio)`
- **Entra:** `idClub: int`
- **Sale:** `list[PartidoResumenDTO]` (lista vacía si el club no tiene partidos)
- **Lanza:** nada

**Paso a paso:**

1. **Le pide al repositorio el resumen de los partidos del club** (`repo.resumen_por_club`), que lee la vista
   `v_partidos_resumen` (ya trae los nombres, sin `JOIN` en el código) filtrando donde el club sea local **o**
   visitante, del más antiguo al más reciente.
2. **Convierte cada `PartidoResumen` en un `PartidoResumenDTO`** con `idPartido`, `fecha`, `estadio`,
   `competencia`, `anioCompetencia`, `clubLocal` y `clubVisitante` (nombres, no ids).

!!! note "Por qué no usa `buscar_por_club`"
    `buscar_por_club` devuelve entidades `Partido` que solo tienen los ids de los clubes. Para mostrar
    nombres habría que consultar cada club uno por uno; la vista ya lo resuelve en una sola consulta.

---

### 3.9 `CambiarClubActivoUseCase`

Valida que un usuario pueda pasar a trabajar con un club (el "club activo" de la sesión).

- **Constructor:** `CambiarClubActivoUseCase(repo: ClubRepositorio)`
- **Entra:** `idUsuario: int`, `idClub: int`
- **Sale:** `ClubDTO(idClub, nombre)` del club a activar
- **Lanza:** `ClubNoEncontradoError`

**Paso a paso:**

1. **Trae los clubes del usuario** (`repo.buscar_por_id_usuario`). Si devuelve `None`, se toma como
   lista vacía.
2. **Recorre esos clubes buscando el que tenga el `idClub` pedido.**
3. **Si lo encuentra,** devuelve su `ClubDTO`.
4. **Si no lo encuentra,** lanza `ClubNoEncontradoError`. Esto cubre tanto un club que no existe como un
   club que existe pero al que el usuario no pertenece.

!!! note "Solo valida, no guarda la sesión"
Este caso de uso solo aplica la regla de negocio. Guardar el club elegido en la sesión es trabajo del
`SessionManager` (`set_active_club`), con el `ClubDTO` que devuelve `ejecutar`. Lo usan el endpoint `PUT /api/sesion/club`
("Usar este club" del front) y `RestaurarSesionUseCase`, que revalida el club recordado al abrir la app.

---

### 3.10 `CrearCategoriaUseCase`

Crea una categoría (ej. `U21`, `Primera`). Sin categorías no se puede inscribir a ningún club en una competencia.

- **Constructor:** `CrearCategoriaUseCase(repo: CompetenciaRepositorio)`
- **Entra:** `CrearCategoriaDTO(nombre)`
- **Sale:** `CategoriaDTO(idCategoria, nombre)`, o `None` si no se pudo guardar
- **Lanza:** `CategoriaDuplicadaError`, `TypeError` (desde la entidad)

**Paso a paso:**

1. **Arma la entidad** `Categoria(nombre)`. Su `__post_init__` valida que el nombre sea un texto.
2. **Busca las categorías existentes** (`repo.obtener_categorias`) y compara los nombres **sin distinguir mayúsculas ni espacios de los
   extremos**: `"u21 "` es la misma categoría que `"U21"`. Si ya existe → `CategoriaDuplicadaError` (la tabla no tiene `UNIQUE` sobre el nombre, así que la regla se aplica acá).
3. **La guarda** (`repo.guardar_categoria`). Si devolvió `None`, devuelve `None`.
4. **Arma el `CategoriaDTO`** con el id asignado.

---

### 3.11 `ListarCategoriasUseCase`

- **Constructor:** `ListarCategoriasUseCase(repo: CompetenciaRepositorio)`
- **Entra:** nada
- **Sale:** `list[CategoriaDTO]` (lista vacía si todavía no hay ninguna)
- **Lanza:** nada

**Paso a paso:** (1) pide todas las categorías (`repo.obtener_categorias`); (2) convierte cada una en un `CategoriaDTO`. Sirve para conocer el `--id-categoria` que pide `competencia inscribir`.

---

### 3.12 `ListarCompetenciasUseCase`

- **Constructor:** `ListarCompetenciasUseCase(repo: CompetenciaRepositorio)`
- **Entra:** nada
- **Sale:** `list[CompetenciaDTO]` (lista vacía si todavía no hay ninguna)
- **Lanza:** nada

**Paso a paso:** (1) pide todas las competencias (`repo.obtener_todas_competencias`); (2) convierte cada una en un `CompetenciaDTO`. Sirve para conocer el `--id-competencia` que pide `competencia inscribir`.

---

### 3.13 `ListarInscripcionesClubUseCase`

Lista las inscripciones de un club **junto con el id de la lista de buena fe de cada una** (es el dato que hace falta para administrar esa lista).

- **Constructor:** `ListarInscripcionesClubUseCase(repo: CompetenciaRepositorio)`
- **Entra:** `idClub: int`
- **Sale:** `list[InscripcionDTO]` (lista vacía si el club no tiene inscripciones)
- **Lanza:** `ListaBuenaFeNoEncontradaError` (solo ante una inconsistencia de datos)

**Paso a paso:**

1. **Pide las inscripciones del club** (`repo.obtener_inscripciones_por_club`).
2. **Por cada una, busca su lista de buena fe** (`repo.obtener_lista_por_inscripcion`). Si alguna no tiene → `ListaBuenaFeNoEncontradaError` (la relación es 1:1: no debería pasar).
3. **Arma un `InscripcionDTO`** con los ids de la inscripción y el `idListaBuenaFe`.

---

### 3.14 `AgregarJugadorAListaBuenaFeUseCase`

Habilita a un jugador en la **lista de buena fe** de una inscripción. Solo los jugadores habilitados en la lista pueden figurar en la carga oficial de un partido.

- **Constructor:** `AgregarJugadorAListaBuenaFeUseCase(repo_competencia: CompetenciaRepositorio, repo_jugador: JugadorRepositorio)`
- **Entra:** `AgregarJugadorListaDTO(idInscripcion, idJugador)`
- **Sale:** `JugadorEnListaDTO(idListaBuenaFe, idInscripcion, idJugador)`, o `None` si no se pudo guardar
- **Lanza:** `InscripcionNoEncontradaError`, `ListaBuenaFeNoEncontradaError`, `JugadorNoEncontradoError`, `JugadorNoPerteneceAlClubError`, `JugadorYaEnListaError`

**Paso a paso:**

1. **Busca la inscripción** (`repo_competencia.buscar_inscripcion_por_id`). Si no existe → `InscripcionNoEncontradaError`.
2. **Busca su lista de buena fe** (`repo_competencia.obtener_lista_por_inscripcion`). Si no tiene → `ListaBuenaFeNoEncontradaError`.
3. **Busca el jugador** (`repo_jugador.buscar_por_id`). Si no existe → `JugadorNoEncontradoError`.
4. **Verifica que el jugador juegue hoy en el club de la inscripción:** consulta su club activo (`repo_jugador.club_activo`, el vínculo con `fechaHasta IS NULL`).
   Si no tiene club activo, o es otro club → `JugadorNoPerteneceAlClubError`.
5. **Verifica que no esté ya en la lista:** trae los jugadores de la lista (`repo_competencia.obtener_jugadores_lista`). Si ya figura → `JugadorYaEnListaError`.
6. **Lo agrega** (`repo_competencia.agregar_jugador_lista`). Si devolvió `None`, devuelve `None`; si no, arma el `JugadorEnListaDTO`.

!!! warning "Regla propuesta, no estaba en el PRD"
    La regla del paso 4 (el jugador debe tener vínculo vigente con el club de la inscripción) se propuso al implementar este caso de uso, para evitar listas con jugadores de otros clubes.
    Si el negocio admite excepciones (préstamos, por ejemplo), es el lugar donde relajarla.

!!! note "Para deshacer una habilitación"
    Ver el caso de uso 17 (`QuitarJugadorDeListaBuenaFeUseCase`).

---

### 3.15 `ListarListaBuenaFeUseCase`

- **Constructor:** `ListarListaBuenaFeUseCase(repo_competencia: CompetenciaRepositorio, repo_jugador: JugadorRepositorio)`
- **Entra:** `idInscripcion: int`
- **Sale:** `list[JugadorDTO]` (lista vacía si todavía no se habilitó a nadie)
- **Lanza:** `InscripcionNoEncontradaError`, `ListaBuenaFeNoEncontradaError`, `JugadorNoEncontradoError` (esta última, solo ante una inconsistencia de datos)

**Paso a paso:**

1. **Busca la inscripción** y **su lista de buena fe** (mismos chequeos que el caso de uso 14).
2. **Trae los jugadores de la lista** (`repo_competencia.obtener_jugadores_lista`): solo vienen ids.
3. **Por cada id, busca el jugador** (`repo_jugador.buscar_por_id`) para obtener su nombre y arma un `JugadorDTO`.

---

### 3.16 `DesvincularJugadorDeClubUseCase`

Da de baja el vínculo vigente de un jugador con su club (cierra la fila del historial `jugadorClub` poniéndole `fechaHasta`). Es lo que permite que un jugador **cambie de club**: sin esto, quedaba vinculado para siempre al primero.

- **Constructor:** `DesvincularJugadorDeClubUseCase(repo_jugador: JugadorRepositorio)`
- **Entra:** `DesvincularJugadorDTO(idJugador, fechaHasta)`
- **Sale:** `VinculoDTO(idJugador, idClub, fechaDesde, fechaHasta)` con el vínculo ya cerrado, o `None` si no se pudo guardar
- **Lanza:** `JugadorNoEncontradoError`, `JugadorSinVinculoActivoError`, `DatoInvalidoError`

**Paso a paso:**

1. **Busca el jugador** (`repo_jugador.buscar_por_id`). Si no existe → `JugadorNoEncontradoError`.
2. **Busca su vínculo vigente** en el historial (`repo_jugador.historial_vinculos`, el que tiene `fechaHasta` vacía).
   Si no hay ninguno → `JugadorSinVinculoActivoError`.
3. **Verifica la fecha de baja:** no puede ser anterior al inicio del vínculo (`dto.fechaHasta < vigente.fechaDesde`
   → `DatoInvalidoError`). El schema también lo impide con un `CHECK`, pero acá se avisa con un mensaje claro.
4. **Cierra el vínculo** (`repo_jugador.cerrar_vinculo`). Si devolvió `None`, devuelve `None`; si no, arma el `VinculoDTO`.

El jugador y el club **no se borran**: el historial queda guardado y el jugador puede vincularse a otro club (caso 3).

---

### 3.17 `QuitarJugadorDeListaBuenaFeUseCase`

Quita a un jugador de la lista de buena fe de una inscripción (deshace una habilitación por error, o una baja).

- **Constructor:** `QuitarJugadorDeListaBuenaFeUseCase(repo_competencia: CompetenciaRepositorio)`
- **Entra:** `QuitarJugadorListaDTO(idInscripcion, idJugador)`
- **Sale:** `JugadorEnListaDTO(idListaBuenaFe, idInscripcion, idJugador)` del jugador quitado, o `None` si no se pudo quitar
- **Lanza:** `InscripcionNoEncontradaError`, `ListaBuenaFeNoEncontradaError`, `JugadorNoEstaEnListaError`

**Paso a paso:**

1. **Busca la inscripción** (`repo_competencia.buscar_inscripcion_por_id`). Si no existe → `InscripcionNoEncontradaError`.
2. **Busca su lista de buena fe** (`repo_competencia.obtener_lista_por_inscripcion`). Si no tiene → `ListaBuenaFeNoEncontradaError`.
3. **Verifica que el jugador esté en la lista** (`repo_competencia.obtener_jugadores_lista`). Si no está → `JugadorNoEstaEnListaError`.
4. **Lo quita** (`repo_competencia.quitar_jugador_lista`). Si no se pudo (`False`), devuelve `None`; si no, arma el `JugadorEnListaDTO`.

Solo se deshace la habilitación en esa lista: el jugador sigue existiendo y sigue en su club.

---

### 3.18 `RestaurarSesionUseCase`

Al abrir la app, convierte la sesión recordada ("Recordarme", US-106) en una sesión viva. Lo llama
`restaurar_sesion` de `infraestructura/composicion.py` al arrancar la API, antes del primer pedido; ningún endpoint lo usa.

- **Constructor:** `RestaurarSesionUseCase(almacen: SesionAlmacen, repo_usuario: UsuarioRepositorio,
  cambiar_club_uc: CambiarClubActivoUseCase, sesion: SessionManager)`
- **Entra:** nada (lee el archivo de sesión a través del puerto `SesionAlmacen`)
- **Sale:** `None`; el resultado es el estado del `SessionManager` (con sesión o sin ella)
- **Lanza:** nada: en el peor caso no abre la sesión y la app arranca en el login (AC4)

**Paso a paso:**

1. **Lee la sesión guardada** (`almacen.cargar()`). Si no hay (o el archivo está dañado), termina.
2. **Vuelve a buscar el usuario en la base** (`repo_usuario.encontrar_por_id`). Si no existe, **o su
   email no coincide** con el guardado, borra el archivo y termina. El email importa: si la base se
   recreó, ese id puede ser de otra persona.
3. **Abre la sesión** con `recordar=True` (así el archivo se reescribe, todavía sin club).
4. **Si había club guardado, lo revalida** con `CambiarClubActivoUseCase`: si sigue siendo del usuario,
   lo deja activo (`set_active_club`); si lanza `ClubNoEncontradoError`, la sesión sigue sin club.

El archivo no es de confianza (cualquiera lo puede editar): por eso todo lo que viene de él se vuelve a
validar contra la base, y la regla "solo clubes vinculados" se reusa en vez de repetirla.

---

### 3.19 `CargarPartidoUseCase` (US-108, rehecho en la US-113, ampliado en la US-114)

- **Archivo:** `cargar_partido.py` · **Repositorios:** `PartidoRepositorio`, `CompetenciaRepositorio`, `JugadorRepositorio`
- **Entra:** `PartidoDTO` (con los cuartos y, para editar, su `idPartido`), `boxscore_propio: BoxscoreDTO`,
  `rival: BoxscoreDTO | TotalesEquipoDTO` y `nombre_rival_nuevo: str | None` (US-114).
- **Sale:** `PartidoDTO` con `idPartido`, o `None` si el repositorio revirtió la transacción.

Qué hace, en orden (todo antes de tocar la base):

1. **Partido:** fecha `AAAA-MM-DD`, local ≠ visitante, el club propio juega el partido y el rival es el otro.
   Si el rival todavía no existe, viene con el id provisorio `ID_CLUB_NUEVO` (0) y su nombre en
   `nombre_rival_nuevo`: los dos juntos o ninguno (US-114).
2. **Club propio:** tiene que estar inscripto en la competencia y categoría, con lista de buena fe; cada
   jugador del boxscore tiene `idJugador`, no se repite y está en esa lista (`JugadorNoEstaEnListaError`).
3. **Rival con totales:** se convierten en `EstadisticaEquipo`, que valida no negativos, convertidos ≤
   lanzados y que los puntos cierren con los tiros (si se cargaron tiros).
4. **Rival con boxscore:** busca su inscripción y su lista (pueden no existir) y su plantel vigente.
   Cada fila con `idJugador` tiene que ser de su plantel o su lista (`JugadorNoPerteneceAlClubError`);
   cada fila sin id se busca por nombre y apellido normalizados (sin tildes ni mayúsculas) y, si no
   está, es un jugador nuevo. Arma un `AltaPlantelRival` con lo que haya que crear (o `None` si no hace falta nada).
5. **Cantidad y resultado (US-114):** como máximo 12 jugadores por equipo (`MAX_JUGADORES_PARTIDO`) y
   sin empate (en básquet no hay).
6. **Cuartos:** si vienen, los dos equipos con la misma cantidad de períodos y cada suma igual a sus puntos.
7. Llama **una vez** a `save_with_boxscore(partido, filas, cuartos, totales, alta_rival, club_rival_nuevo)`:
   el club rival nuevo, el alta del rival, el partido, los boxscores, los cuartos y los totales van en la
   misma transacción. Con `idPartido` el repositorio actualiza el partido y reemplaza sus filas (editar).

Ejemplo: Atenas (club activo) le gana a Pesca, que no tiene inscripción, y se carga el boxscore de Pesca
con «Juan Rival». En una sola transacción se crean la inscripción de Pesca, su lista, el jugador Juan
Rival (vinculado a Pesca desde la fecha del partido y habilitado en la lista) y el partido. En el
partido siguiente, «JUAN rival» se reconoce y no se duplica.

### 3.20 Editar, eliminar y clubes rivales (US-114)

| Caso de uso                  | Archivo                    | Entra              | Sale                 | Qué valida                                                                   |
| ---------------------------- | -------------------------- | ------------------ | -------------------- | ---------------------------------------------------------------------------- |
| `ObtenerPartidoUseCase`      | `obtener_partido.py`       | `id_partido: int`  | `PartidoDTO \| None` | Nada: trae el partido con sus cuartos para llenar la pantalla de edición      |
| `ObtenerBoxscoreJugadorUseCase` | `obtener_boxscore_jugador.py` | `id_jugador: int` | `list[BoxscoreFilaDTO]` | Nada: una fila por partido del jugador, en orden de fecha, para su ficha |
| `EliminarPartidoUseCase`     | `eliminar_partido.py`      | `id_partido: int`  | `bool`               | Nada: borra partido, boxscore, cuartos y totales (el alta del rival queda)    |
| `ListarClubesRivalesUseCase` | `listar_clubes_rivales.py` | _(nada)_           | `list[ClubDTO]`      | Los clubes sin ningún usuario                                                 |
| `RenombrarClubUseCase`       | `renombrar_club.py`        | `RenombrarClubDTO` | `ClubDTO \| None`    | Que exista (`ClubNoEncontradoError`), que no sea propio (`ClubEnUsoError`) y que el nombre no lo use otro club (`ClubYaExisteError`) |
| `EliminarClubUseCase`        | `eliminar_club.py`         | `id_club: int`     | `bool`               | Que no sea propio ni tenga partidos (`ClubEnUsoError`)                        |
| `ListarJugadoresTodosUseCase` | `listar_jugadores_todos.py` | _(nada)_         | `list[JugadorConClubDTO]` | Nada: todos los jugadores con su club vigente (`None` si no tiene), para «En todos los clubes» |

Ejemplo: al cargar un partido se escribió «Pezca». En «Mis clubes → Clubes rivales» se renombra a
«Pesca» (aunque ya tenga partidos). Si se hubiera creado sin partidos, también se podría borrar.

## 4. DTOs

Todos son `@dataclass` simples, sin lógica, en `src/aplicacion/dtos/`.

| Archivo              | DTO                      | Campos                                                                             | Dirección | Lo usa                                                                       |
| -------------------- | ------------------------ | ---------------------------------------------------------------------------------- | --------- | ---------------------------------------------------------------------------- |
| `jugador_dto.py`     | `CrearJugadorDTO`        | `nombre`, `apellido`, `anioNacimiento` (opcional)                                  | entrada   | `RegistrarJugadorUseCase`                                                    |
| `jugador_dto.py`     | `JugadorDTO`             | `nombre_completo`, `id`, `anioNacimiento`                                          | salida    | `RegistrarJugadorUseCase`, `ListarJugadoresClubUseCase`, `ListarListaBuenaFeUseCase` |
| `club_dto.py`        | `CrearClubDTO`           | `nombre`                                                                           | entrada   | `CrearClubUseCase`                                                           |
| `club_dto.py`        | `ClubDTO`                | `idClub`, `nombre`                                                                 | salida    | `CrearClubUseCase`, `ListarClubesUsuarioUseCase`, `CambiarClubActivoUseCase` |
| `club_dto.py`        | `VincularJugadorClubDTO` | `idJugador`, `idClub`, `fechaDesde`                                                | entrada   | `VincularJugadorAClubUseCase`                                                |
| `club_dto.py`        | `DesvincularJugadorDTO`  | `idJugador`, `fechaHasta`                                                          | entrada   | `DesvincularJugadorDeClubUseCase`                                            |
| `club_dto.py`        | `VinculoDTO`             | `idJugador`, `idClub`, `fechaDesde`, `fechaHasta` (`None` si sigue vigente)        | salida    | `VincularJugadorAClubUseCase`, `DesvincularJugadorDeClubUseCase`             |
| `competencia_dto.py` | `CrearCompetenciaDTO`    | `nombre`, `anio`, `tipo` (opcional)                                                | entrada   | `CrearCompetenciaUseCase`                                                    |
| `competencia_dto.py` | `CompetenciaDTO`         | `idCompetencia`, `nombre`, `anio`, `tipo`                                          | salida    | `CrearCompetenciaUseCase`, `ListarCompetenciasUseCase` |
| `competencia_dto.py` | `InscribirClubDTO`       | `idClub`, `idCategoria`, `idCompetencia`, `fechaPresentacion`                      | entrada   | `InscribirClubEnCompetenciaUseCase`                                          |
| `competencia_dto.py` | `InscripcionDTO`         | `idInscripcion`, `idClub`, `idCategoria`, `idCompetencia`, `idListaBuenaFe`        | salida    | `InscribirClubEnCompetenciaUseCase`, `ListarInscripcionesClubUseCase` |
| `partido_dto.py`     | `PartidoResumenDTO`      | `idPartido`, `fecha`, `estadio`, `competencia`, `anioCompetencia`, `clubLocal`, `clubVisitante` | salida    | `ListarPartidosPorClubUseCase`                                  |
| `categoria_dto.py`    | `CrearCategoriaDTO`      | `nombre`                                                                           | entrada   | `CrearCategoriaUseCase` |
| `categoria_dto.py`    | `CategoriaDTO`           | `idCategoria`, `nombre`                                                            | salida    | `CrearCategoriaUseCase`, `ListarCategoriasUseCase` |
| `lista_buena_fe_dto.py` | `AgregarJugadorListaDTO` | `idInscripcion`, `idJugador`                                                     | entrada   | `AgregarJugadorAListaBuenaFeUseCase` |
| `lista_buena_fe_dto.py` | `QuitarJugadorListaDTO` | `idInscripcion`, `idJugador`                                                    | entrada   | `QuitarJugadorDeListaBuenaFeUseCase` |
| `lista_buena_fe_dto.py` | `JugadorEnListaDTO`    | `idListaBuenaFe`, `idInscripcion`, `idJugador`                                     | salida    | `AgregarJugadorAListaBuenaFeUseCase`, `QuitarJugadorDeListaBuenaFeUseCase` |

---

## 5. Excepciones de dominio

Definidas en `src/dominio/exceptions.py`. Todas heredan de `ErrorDeDominio`, así que la API las traduce
juntas con un solo manejador de `ErrorDeDominio` (en `infraestructura/api/errores.py`).

| Excepción                                                | La lanza                                                                                       | Cuándo                                                                      |
| -------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- |
| `JugadorNoEncontradoError`                               | `VincularJugadorAClubUseCase`, `DesvincularJugadorDeClubUseCase`, `AgregarJugadorAListaBuenaFeUseCase`, `ListarListaBuenaFeUseCase` | El `idJugador` no existe                                                    |
| `ClubNoEncontradoError`                                  | `VincularJugadorAClubUseCase`, `InscribirClubEnCompetenciaUseCase`, `CambiarClubActivoUseCase` | El club no existe (o, en `CambiarClubActivo`, el usuario no pertenece a él) |
| `VinculoActivoExistenteError`                            | `VincularJugadorAClubUseCase`                                                                  | El jugador ya tiene un club activo (el mismo u otro)                        |
| `VinculoSuperpuestoError`                                | `VincularJugadorAClubUseCase`                                                                  | El vínculo nuevo empieza antes de que termine uno anterior del jugador      |
| `JugadorSinVinculoActivoError`                           | `DesvincularJugadorDeClubUseCase`                                                              | El jugador no tiene un club activo al que darle de baja                     |
| `JugadorNoEstaEnListaError`                              | `QuitarJugadorDeListaBuenaFeUseCase`                                                           | El jugador no está en la lista de buena fe de esa inscripción               |
| `DatoInvalidoError`                                      | Las entidades (`__post_init__`), `DesvincularJugadorDeClubUseCase` e `InscribirClubEnCompetenciaUseCase` | Un valor del tipo correcto pero inválido: nombre vacío, año imposible, fecha de baja anterior al inicio |
| `CompetenciaNoEncontradaError`                           | `InscribirClubEnCompetenciaUseCase`                                                            | La competencia no existe                                                    |
| `CategoriaNoEncontradaError`                             | `InscribirClubEnCompetenciaUseCase`                                                            | La categoría no existe                                                      |
| `InscripcionDuplicadaError`                              | `InscribirClubEnCompetenciaUseCase`                                                            | El club ya está inscripto en esa competencia y categoría                    |
| `CredencialesInvalidasError`                             | `LoginLocalUseCase`                                                                            | El email no existe o la contraseña no coincide (mismo mensaje en los dos casos) |
| `EmailYaRegistradoError`                                 | `RegistrarEntrenadorUseCase`                                                                   | Ya hay un usuario con ese email                                             |
| `ClubYaExisteError`                                      | `CrearClubUseCase`                                                                             | Ya hay un club con ese nombre (sin distinguir mayúsculas)                   |
| `CategoriaDuplicadaError` | `CrearCategoriaUseCase` | Ya existe una categoría con ese nombre (sin distinguir mayúsculas ni espacios de los extremos) |
| `InscripcionNoEncontradaError` | `AgregarJugadorAListaBuenaFeUseCase`, `QuitarJugadorDeListaBuenaFeUseCase`, `ListarListaBuenaFeUseCase` | La inscripción no existe |
| `ListaBuenaFeNoEncontradaError` | `AgregarJugadorAListaBuenaFeUseCase`, `QuitarJugadorDeListaBuenaFeUseCase`, `ListarListaBuenaFeUseCase`, `ListarInscripcionesClubUseCase` | La inscripción no tiene lista de buena fe (no debería pasar: es 1:1 y se crean juntas) |
| `JugadorNoPerteneceAlClubError` | `AgregarJugadorAListaBuenaFeUseCase` | El jugador no tiene un vínculo vigente con el club de la inscripción |
| `JugadorYaEnListaError` | `AgregarJugadorAListaBuenaFeUseCase` | El jugador ya está habilitado en esa lista |
| `ClubEnUsoError` | `RenombrarClubUseCase`, `EliminarClubUseCase` | El club es propio de un usuario o (al eliminar) tiene partidos cargados |

Además, las entidades pueden lanzar `TypeError` (tipo incorrecto) al construirse. Esa **no** es una excepción
de dominio: es un error de programación (un bug), no algo que el usuario pueda corregir, y no se atrapa.
`DatoInvalidoError` sí es de dominio, y además hereda de `ValueError`: así el código que ya capturaba
`ValueError` sigue funcionando, y la API la devuelve como un mensaje más.

---

## 6. Cómo se usa un caso de uso

El armado de dependencias lo hace `armar_dependencias` de `infraestructura/composicion.py`, nunca el caso de uso:

```python
conexion = SQLiteManager(r.DB_FILE, r.MIGRATIONS_DIR, r.VISTA_SQL).connect()

# Un repositorio: casos de uso 1, 2, 4, 6, 7, 8, 9, 10, 11, 12, 13, 16 y 17
caso_uso = RegistrarJugadorUseCase(SqliteJugadorRepositorio(conexion))
jugador = caso_uso.ejecutar(CrearJugadorDTO(nombre="Manu", apellido="Ginobili", anioNacimiento=1977))

# Dos repositorios: casos de uso 3, 5, 14 y 15
caso_uso = InscribirClubEnCompetenciaUseCase(
    repo_competencia=SqliteCompetenciaRepositorio(conexion),
    repo_club=SqliteClubRepositorio(conexion),
)
```

En un test se pasa un repositorio falso en lugar del SQLite: como el constructor recibe la interfaz, el
caso de uso no se entera de la diferencia.

## 7. Estado en la interfaz

La CLI se retiró en la US-105, y la GUI de Flet, en la US-242. Hoy el front de `web/` llama a estos casos de uso a través de la API
(ver [15-api-local-fastapi.md](15-api-local-fastapi.md)). Las columnas "Pantalla en Flet" y "Estado" son historia: dicen qué pantalla de Flet
los llevó y en qué historia. Los casos de uso siguientes ya están implementados y testeados.

| Caso de uso                          | Pantalla en Flet                 | Estado                                                                                        |
| ------------------------------------ | ------------------------------ | --------------------------------------------------------------------------------------------- |
| `RegistrarEntrenadorUseCase`         | `RegistroScreen` (US-105)      | ✅ En Flet (US-105)                                                                          |
| `LoginLocalUseCase`                  | `LoginScreen` (US-105)         | ✅ En Flet (US-105)                                                                          |
| `RegistrarJugadorUseCase`            | `JugadoresScreen` (US-112)     | ✅ En Flet (US-112)                                                                          |
| `CrearClubUseCase`                   | `ClubesScreen` (US-106)        | ✅ En Flet (US-106)                                                                          |
| `VincularJugadorAClubUseCase`        | `JugadoresScreen` (US-112)     | ✅ En Flet (US-112)                                                                          |
| `CrearCompetenciaUseCase`            | `CompetenciasScreen` (US-107)  | ✅ En Flet (US-107, recibe categorías al crear)                                             |
| `InscribirClubEnCompetenciaUseCase`  | `InscripcionesScreen` (US-107) | ✅ En Flet (US-107, valida categoría habilitada)                                            |
| `ListarClubesUsuarioUseCase`         | `ClubesScreen` (US-106)        | ✅ En Flet (US-106; el usuario sale de la sesión)                                            |
| `ListarJugadoresClubUseCase`         | `ListaBuenaFeScreen` (US-107) / `JugadoresScreen` (US-112) | ✅ En `ListaBuenaFeScreen` (US-107); alta/baja en US-112           |
| `ListarPartidosPorClubUseCase`       | `PartidosScreen` (US-112)      | ✅ En Flet (US-112)                                                                          |
| `CambiarClubActivoUseCase`           | `ClubesScreen` (US-106)        | ✅ En Flet (US-106): "Usar este club" + `SessionManager.set_active_club`                    |
| `RestaurarSesionUseCase`             | _(ninguna: al abrir la app)_   | ✅ US-106, lo llama `restaurar_sesion` (`composicion.py`)                                                   |
| `CrearCategoriaUseCase`              | `CategoriasScreen` (US-113)    | ✅ En Flet (US-107; desde la US-113 en su propia pestaña)                                    |
| `ListarCategoriasUseCase`            | `CompetenciasScreen` (US-107)  | ✅ En Flet (US-107)                                                                          |
| `ListarCompetenciasUseCase`          | `CompetenciasScreen` (US-107)  | ✅ En Flet (US-107)                                                                          |
| `ListarInscripcionesClubUseCase`     | `InscripcionesScreen` (US-107) | ✅ En Flet (US-107)                                                                          |
| `AgregarJugadorAListaBuenaFeUseCase` | `ListaBuenaFeScreen` (US-107)  | ✅ En Flet (US-107)                                                                          |
| `ListarListaBuenaFeUseCase`          | `ListaBuenaFeScreen` (US-107)  | ✅ En Flet (US-107)                                                                          |
| `DesvincularJugadorDeClubUseCase`    | `JugadoresScreen` (US-112)     | ✅ En Flet (US-112)                                                                          |
| `QuitarJugadorDeListaBuenaFeUseCase` | `ListaBuenaFeScreen` (US-107)  | ✅ En Flet (US-107)                                                                          |

**Categorías por competencia (US-107):** una competencia habilita las categorías que juega (tabla `competenciaCategoria`) y solo se puede inscribir un club en una categoría habilitada:

| Caso de uso                              | Pantalla en Flet                 | Estado                                                                 |
| ---------------------------------------- | ------------------------------ | ---------------------------------------------------------------------- |
| `HabilitarCategoriaEnCompetenciaUseCase` | `CompetenciasScreen` (US-107)  | ✅ En Flet: botón «Categorías» de cada fila (US-113)                 |
| `ListarCategoriasDeCompetenciaUseCase`   | `InscripcionesScreen` (US-107) | ✅ En Flet (US-107)                                                  |
| `QuitarCategoriaDeCompetenciaUseCase`    | `CompetenciasScreen` (US-107)  | ✅ En Flet (US-107; rechaza si hay clubes inscriptos)                |
| `CambiarCategoriasDeCompetenciaUseCase`  | _(API, US-239)_                | Habilita y quita varias en un solo pedido, todo o nada                 |
| `CrearCompetenciaUseCase`                | `CompetenciasScreen` (US-107)  | ✅ Extendido y en Flet (US-107): recibe las categorías al crear      |
| `InscribirClubEnCompetenciaUseCase`      | `InscripcionesScreen` (US-107) | ✅ Extendido y en Flet (US-107): rechaza una categoría no habilitada |
| `EliminarCompetenciaUseCase`             | `CompetenciasScreen` (US-107)  | ✅ En Flet (US-107; rechaza si tiene inscripciones o partidos)       |
| `EliminarCategoriaUseCase`               | `CategoriasScreen` (US-113)    | ✅ En Flet (rechaza si está en uso en alguna competencia)            |
| `EliminarInscripcionUseCase`             | `InscripcionesScreen` / `ListaBuenaFeScreen` (US-107) | ✅ En Flet (US-107; borra también su lista 1:1 si no hay partidos) |
| `VaciarListaBuenaFeUseCase`              | `ListaBuenaFeScreen` (US-107)  | ✅ En Flet (US-107; quita todos los jugadores de la lista)           |

**Partidos (US-108, rehecha en la US-113, edición y rivales en la US-114):**

| Caso de uso                             | Pantalla en Flet                            | Estado                                                                    |
| --------------------------------------- | ----------------------------------------- | ------------------------------------------------------------------------- |
| `CargarPartidoUseCase`                  | `CargaPartidoScreen`                      | ✅ En Flet: boxscore propio + totales o boxscore del rival (sección 3.19) |
| `ObtenerBoxscorePartidoUseCase`         | `PartidosScreen` (US-112)                 | ✅ En Flet: detalle del partido                                          |
| `ObtenerTotalesPartidoUseCase`          | `PartidosScreen` (US-113)                 | ✅ En Flet: tabla «Totales por equipo» del detalle                       |
| `ListarLideresClubUseCase`              | `InicioScreen` (US-113)                   | ✅ Totales de cada jugador del club; el front arma los rankings de Inicio |
| `ObtenerBoxscoreJugadorUseCase`         | `/jugadores/ver` (US-408)                 | ✅ Ficha del jugador; nunca estuvo en Flet                                |
| `AgregarJugadoresAListaBuenaFeUseCase`  | `ListaBuenaFeScreen` (US-113)             | ✅ En Flet: alta masiva con casillas                                     |
| `ListarClubesUseCase`                   | `CargaPartidoScreen`                      | ✅ En Flet: opciones del rival                                           |
| `ObtenerPartidoUseCase`                 | `CargaPartidoScreen` (US-114)             | ✅ En Flet: «Editar partido» llega con lo guardado                       |
| `EliminarPartidoUseCase`                | `PartidosScreen` (US-114)                 | ✅ En Flet: «Eliminar partido» con confirmación                          |
| `ListarClubesRivalesUseCase`            | `ClubesScreen` (US-114)                   | ✅ En Flet: sección «Clubes rivales»                                     |
| `RenombrarClubUseCase`                  | `ClubesScreen` (US-114)                   | ✅ En Flet: diálogo «Renombrar club rival»                               |
| `EliminarClubUseCase`                   | `ClubesScreen` (US-114)                   | ✅ En Flet: solo rivales sin partidos                                    |
| `AgregarJugadoresAListaBuenaFeUseCase`  | `InscripcionesScreen` (US-114)            | ✅ También al inscribirse: «Agregar todo el plantel a la lista»            |
| `ListarJugadoresTodosUseCase`           | `JugadoresScreen` (US-114)                | ✅ En Flet: «En todos los clubes» y en qué club está un homónimo         |

Cómo abrir la aplicación y qué se puede hacer hoy: [RUNBOOK](../../RUNBOOK.md). Cómo está armada la interfaz:
[16-front-nextjs.md](16-front-nextjs.md) y [15-api-local-fastapi.md](15-api-local-fastapi.md).
