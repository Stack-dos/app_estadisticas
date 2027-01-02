# Arquitectura del Sistema: StatsPro Basketball

> Describe la **v1.2.0**. Los mismos temas, en dibujos: [diagramas.md](../diagramas/diagramas.md).

## 1. Introducción

Para cumplir con los requerimientos de **portabilidad**, **testabilidad** y **ejecución local-first** definidos en el PRD, el sistema adopta una **Arquitectura Limpia (Clean Architecture)** con un enfoque **Hexagonal**.

Esta estructura permite que la lógica de negocio (reglas del básquet y cálculos estadísticos) sea independiente de la base de datos (SQLite), de la interfaz de usuario (hoy, un front en Next.js dentro de una ventana de escritorio) y de las librerías externas (openpyxl y pdfplumber para leer planillas).

> **Historia:** hasta la US-104 la interfaz era una CLI (`argparse`); en la US-105 se retiró y la reemplazó la GUI. Por qué se tomó esa decisión: `docs/context_ia/2026-10-31-retiro-cli-y-gui-en-hito-1.md`.

!!! note "Nombres reales del proyecto"
    La primera versión de esta guía se escribió como diseño previo y usaba nombres en inglés (`domain`, `use_cases`, `Protocol`).
    El proyecto quedó con **nombres en español** (`dominio`, `casos_uso`) y con clases abstractas `ABC` para los contratos
    (ver [07-protocolos.md](07-protocolos.md) para la comparación). Esta versión describe lo que realmente existe.

---

## 2. Capas de la Aplicación

La regla de oro es que **las dependencias apuntan siempre hacia adentro**:

```text
API local ──►  aplicacion (casos de uso)  ──►  dominio (entidades, contratos, excepciones)
                                                  ▲
infraestructura/repositorios (SQLite) ──────────┘  implementan los contratos del dominio
```

### 2.1 Capa de Dominio (`src/dominio`)

Es el corazón del sistema. No tiene dependencias de ninguna librería externa ni de otras capas.

- **Entidades (`entidades/`):** `dataclasses` puras que representan los objetos del negocio y **validan sus datos al construirse** (`__post_init__`):
  `Usuario`, `Club` y `UsuarioClub`, `Jugador` y `JugadorClub`, `Competencia`, `Categoria`, `Inscripcion`, `ListaBuenaFe`, `JugadorListaBuenaFe`,
  `Partido`, `PartidoCuarto`, `JugadorPartido` (el boxscore de un jugador en un partido) y `EstadisticaEquipo` (los totales de un equipo sin boxscore). Las entidades relacionadas comparten archivo (ej. `competencia.py` tiene cinco).
  Validan **tipos** (`TypeError`, un bug del programa) y **valores** (`DatoInvalidoError`, un error del usuario: nombre vacío o año imposible). También hay
  *modelos de lectura* sin validación, que son lo que devuelven las consultas: `PartidoResumen`, `BoxscoreFila`, `TotalesEquipoFila`, `LiderClub` y `JugadorConClub`.
- **Contratos / Puertos (`repositorios/`):** interfaces `ABC` (`ClubRepositorio`, `JugadorRepositorio`, `CompetenciaRepositorio`, `PartidoRepositorio`, `UsuarioRepositorio`).
  Definen **qué** debe poder hacer un repositorio (ej: `JugadorRepositorio.guardar()`), pero no **cómo**.
- **Servicios (`servicios/`):** `PasswordHasher`, el contrato para hashear contraseñas.
- **Versiones (`versiones.py`):** compara números de versión, para saber si salió una más nueva.
- **Excepciones (`exceptions.py`):** errores de negocio, todos hijos de `ErrorDeDominio` (ej: `VinculoActivoExistenteError`, `DatoInvalidoError`).
  `DatoInvalidoError` además hereda de `ValueError`, para que el código que ya capturaba `ValueError` siga funcionando.

### 2.2 Capa de Aplicación / Casos de Uso (`src/aplicacion`)

Contiene la lógica de la aplicación y los orquestadores.

- **Casos de uso (`casos_uso/`):** clases con un método `ejecutar()` que realizan una acción del usuario, como `RegistrarJugadorUseCase` o `InscribirClubEnCompetenciaUseCase`.
  Reciben los repositorios **por constructor** (Inyección de Dependencias). Detalle de cada uno en [03-casos-de-uso.md](03-casos-de-uso.md).
- **Servicios (`servicios/`):** `SessionManager`, la sesión (quién inició sesión y con qué club trabaja). Vive en memoria y, con "Recordarme", la copia en un archivo a través del
  **puerto** `SesionAlmacen`, que está en esta capa (y no en el dominio, como `PasswordHasher`) porque su contrato usa `SessionDTO`, un DTO de la aplicación.
  También están acá `UnidadDeTrabajo` (agrupa varios repositorios en una transacción), `IdentificadorJugadores` y `validar_totales.py` (los usa la importación) y los puertos
  `FuenteDeVersiones` y `EstadoAvisoAlmacen` (el aviso de versión nueva).
- **DTOs (`dtos/`):** objetos planos que viajan entre la API y los casos de uso (`CrearJugadorDTO`, `JugadorDTO`, ...).

### 2.3 Capa de Infraestructura (`src/infraestructura`)

Implementaciones técnicas y herramientas externas.

- **Persistencia (`persistencia/`):** `SQLiteManager` (conexión, migraciones, vistas, seed), `migraciones.py` (las aplica con `yoyo-migrations`), `backup_service.py` (la copia antes de migrar), `unidad_de_trabajo.py`, `sync_helpers.py` (anota los cambios para la futura sincronización) y los scripts SQL en `sql/` (`migrations/`, `views.sql`, `seed.sql`, `limpieza.sql`).
- **Repositorios (`repositorios/`):** implementaciones `Sqlite*Repositorio` de los contratos del dominio.
- **API local (`api/`):** el adaptador de entrada (US-236): los casos de uso por HTTP, con **FastAPI**. `errores.py` traduce los errores (con `registrar_error` de `errores_usuario.py`) y `obtener_deps` (en `contexto.py`) arma las dependencias en cada pedido. Detalle en [15-api-local-fastapi.md](15-api-local-fastapi.md).
- **Escritorio (`escritorio.py`):** abre la ventana de pywebview con el front y levanta la API en un `ServidorLocal` (`api/servidor.py`). El front es Next.js y vive en `web/`, fuera de `src/`. Detalle en [16-front-nextjs.md](16-front-nextjs.md).
- **Armado (`composicion.py`):** `armar_dependencias` crea repositorios y casos de uso sobre una conexión, y `restaurar_sesion` restaura la sesión recordada. Lo usa la API.
- **Seguridad (`security/`):** `Pbkdf2PasswordHasher`, la implementación del puerto `PasswordHasher` del dominio.
- **Logger (`logger.py`):** configuración central del logging (ver [01-logger.md](01-logger.md)).
- **Ingesta (`ingest/`):** lee los listados de jugadores y las planillas de partido de Gesdeportiva, en Excel y en PDF. `lectores.py` elige el lector según el archivo, y el resultado es siempre un DTO.
- **Observabilidad (`observabilidad.py`):** el contexto de cada acción en el log (US-110).
- **Aviso de versión (`github_releases_fuente.py`):** pregunta a GitHub si salió una versión nueva.
- **Análisis (`analytics/`):** *(todavía no existe)* el motor de estadísticas avanzadas de la épica H2-E2 (v1.3.0).

### 2.4 Piezas transversales (`src/` raíz)

- **`main.py`:** punto de entrada. Solo llama a `ejecutar()` de `infraestructura/escritorio.py`; el armado vive ahí.
- **`utils.py`:** helpers **puros** que usan todas las capas (`id_persistido`). No importa nada de `infraestructura`: una capa interna nunca puede depender de una externa.
- **`config/`:** `rutas.py` (base de datos, scripts SQL, front y logs) y `version.py` (el número de versión).

---

## 3. Estructura de Directorios

```text
src/
├── main.py                       # Punto de entrada: llama a ejecutar() de escritorio.py
├── utils.py                      # Helpers puros compartidos
├── config/
│   ├── rutas.py                  # Rutas de la base de datos, scripts SQL, el front y los logs
│   └── version.py                # El número de versión
├── assets/guia.md                # La guía de uso que se lee dentro de la app
├── dominio/
│   ├── entidades/                # Entidades de básquet (club, jugador, competencia, partido, usuario)
│   ├── repositorios/             # Contratos ABC de los repositorios (puertos)
│   ├── servicios/                # Contrato PasswordHasher
│   ├── versiones.py              # Comparar números de versión
│   └── exceptions.py             # Excepciones de negocio (ErrorDeDominio y derivadas)
├── aplicacion/
│   ├── casos_uso/                # Lógica de aplicación (un archivo por acción)
│   ├── servicios/                # SessionManager, UnidadDeTrabajo, identificar jugadores, validar totales
│   └── dtos/                     # Data Transfer Objects para comunicación con la API
└── infraestructura/
    ├── escritorio.py             # Abre la ventana (pywebview) y levanta la API
    ├── composicion.py            # armar_dependencias y restaurar_sesion, sobre una conexión
    ├── errores_usuario.py        # registrar_error: el mensaje que ve el usuario, y el log
    ├── logger.py
    ├── observabilidad.py         # Contexto de cada acción en el log
    ├── github_releases_fuente.py # Si salió una versión nueva
    ├── ingest/                   # Lectores de Excel y PDF de Gesdeportiva
    ├── api/                      # API local con FastAPI: app, servidor, errores, middlewares, rutas/
    ├── persistencia/
    │   ├── database_manager.py   # SQLiteManager
    │   ├── migraciones.py        # Aplica las migraciones pendientes con yoyo-migrations
    │   ├── backup_service.py     # La copia antes de migrar
    │   ├── unidad_de_trabajo.py  # Una transacción para varios repositorios
    │   ├── json_sesion_almacen.py # JsonSesionAlmacen: la sesión recordada en ~/.statspro/session.json
    │   └── sql/                  # migrations/ (numeradas), views.sql, seed.sql, limpieza.sql
    ├── repositorios/             # Implementaciones SQLite de los repositorios
    └── security/                 # Pbkdf2PasswordHasher

web/                              # Front en Next.js: `npm run build` lo deja en web/out/
├── app/                          # Una carpeta por pantalla
├── components/                   # Componentes compartidos y por área (partidos/, jugadores/, torneos/...)
├── lib/                          # Pedidos a la API y funciones sin interfaz
├── tests/                        # Vitest
└── e2e/                          # Playwright: navegador contra la API real

tests/
├── conftest.py                   # Fixtures compartidas (bases en memoria, fábricas de datos)
├── unit/                         # Tests sin base de datos (entidades, casos de uso, escritorio sin ventana)
└── integration/                  # Tests con SQLite real (repositorios, migraciones, API con TestClient)
```

---

## 4. Beneficios para el Proyecto

1. **Testabilidad del Motor Estadístico:** cuando existan los cálculos de eficiencia (PPP, eFG%), se van a poder testear con objetos en memoria, sin escribir en una base.
2. **Independencia de la Base de Datos:** Si en el futuro se requiere cifrar la DB (SQLCipher) o migrar a una base de datos distribuida, solo se cambia la implementación en `infraestructura/repositorios`.
3. **Evolución de la UI:** la interfaz ya cambió dos veces (de la CLI a Flet y de Flet a Next.js) sobre los mismos casos de uso y el mismo dominio.
4. **Tests rápidos:** los casos de uso se prueban con repositorios falsos (`unittest.mock`), sin base de datos (ver [09-testing.md](09-testing.md)).

---

## 5. Patrones de Diseño e Implementación

Para asegurar un código profesional y mantenible, se utilizan los siguientes patrones:

### 5.1 Inyección de Dependencias (DI)

Es el mecanismo por el cual un objeto recibe sus dependencias de una fuente externa en lugar de crearlas él mismo.

- **¿Cómo se aplica?** El composition root (`armar_dependencias` en `infraestructura/composicion.py`) arma los repositorios reales y se los pasa al constructor de cada caso
  de uso (`LoginLocalUseCase(repo_usuario, hasher)`). La API lo llama en cada pedido (`obtener_deps`), y los endpoints reciben las dependencias por parámetro. En los tests de los casos de uso se les pasa un mock.
- **Beneficio:** Permite que el Caso de Uso trabaje con una _interfaz_ (`JugadorRepositorio`) y no con una implementación concreta. Si queremos testear, le pasamos un `MagicMock(spec=JugadorRepositorio)` y el código funciona igual.

### 5.2 Repository Pattern

Actúa como una mediación entre el dominio y la persistencia. Provee una interfaz tipo "colección" (guardar, buscar) para acceder a las entidades, ocultando las consultas SQL detrás de métodos limpios.
Ver [el detalle del patrón](../arquitectura/01-repository-pattern.md).

### 5.3 Factory Pattern

*(Todavía no se usa.)* La US-104 resolvió el hasheo sin fábrica: `RegistrarEntrenadorUseCase` recibe un `PasswordHasher` por constructor y hashea antes de crear el `Usuario`.

### 5.4 Un router por área y una carpeta por ruta (antes, Command Pattern)

Cada área de la API vive en su propio archivo dentro de `api/rutas/`, con su `router`, y `app.py` los registra. En el front, cada pantalla es una carpeta de `web/app/`: `app/(interna)/clubes/page.tsx` es la ruta `/clubes`.
Agregar una pantalla o un endpoint no obliga a tocar los demás ni a escribir un `if/elif` gigante. Cumple el rol que tenía el Command Pattern en la CLI retirada
([06-patron-command.md](06-patron-command.md)). En la versión de Flet, cada pantalla vivía en `ui/flet/screens/` y se registraba en la tabla de rutas de `app.py`; el detalle está en [13-gui-flet-y-eventos.md](13-gui-flet-y-eventos.md).

---

## 6. Modelo de Dominio

El dibujo completo, con los campos, está en [diagramas.md](../diagramas/diagramas.md#4-las-entidades-del-dominio).

### 6.1 Entidades Principales

1. **Usuario (Entrenador):** Posee credenciales y gestiona sus clubes.
2. **Club:** Entidad base. Tiene un nombre y se vincula a un usuario.
3. **Jugador:** Datos básicos (nombre, apellido y nacimiento opcional).
4. **Competencia:** Torneos con año y tipo definidos.
5. **Partido:** Evento que vincula dos clubes en una competencia y fecha determinada.
6. **Estadística (Boxscore):** El registro atómico de acciones (puntos, rebotes) de un jugador en un partido específico. En el código es `JugadorPartido`. Desde la US-233 también guarda dorsal, titular, `VAL` y `+/-`, si se conocen.
7. **Totales de equipo:** `EstadisticaEquipo`, cuando de un equipo solo se saben los totales o el resultado.

### 6.2 Interrelaciones Clave

- **Relación Usuario-Club (N:M):** Un DT puede dirigir varios clubes; un club puede tener varios asistentes vinculados.
- **Relación Jugador-Club (N:M con historial):** Un jugador puede haber pasado por varios clubes. Se gestiona con fechas (`fechaDesde`, `fechaHasta`); un vínculo sin `fechaHasta` es el vigente.
- **Estructura Competitiva:**
  - `Inscripcion` vincula un `Club` + `Categoria` + `Competencia`.
  - La `Lista de Buena Fe` es la lista de jugadores habilitados para esa `Inscripcion` (relación 1:1).
- **El Partido:** Es el eje central. Vincula la `Competencia` y la `Categoria` con el `Club Local` y el `Club Visitante`. Las estadísticas se cuelgan del `Partido`.

---

## 7. Los casos de uso

Los principales de cada área. El detalle (qué recibe y devuelve cada uno, paso a paso) está en [03-casos-de-uso.md](03-casos-de-uso.md).

### 7.1 Gestión de Identidad (Auth) y sesión — *US-104 a US-106, implementada*

- `RegistrarEntrenadorUseCase`: Crea un perfil local con password hasheado.
- `LoginLocalUseCase`: Valida credenciales; la API guarda al usuario en el `SessionManager` (y, con "Recordarme", en el archivo de sesión).
- `CambiarClubActivoUseCase`: valida y establece el club con el que se trabaja; el endpoint `PUT /api/sesion/club` lo guarda en la sesión (US-106).
- `RestaurarSesionUseCase`: Al abrir la app, restaura la sesión recordada revalidando usuario y club contra la base (US-106).

### 7.2 Gestión Administrativa — *US-103, implementada*

- `CrearClubUseCase`: Registra un nuevo club y vincula al usuario que lo crea, en una sola transacción; no permite nombres repetidos.
- `RegistrarJugadorUseCase`: Crea un jugador en el sistema.
- `VincularJugadorAClubUseCase`: Registra la pertenencia de un jugador a un club en un periodo.
- `CrearCompetenciaUseCase`: Registra ligas o torneos.
- `InscribirClubEnCompetenciaUseCase`: Crea la relación Club-Categoría-Competencia y su lista de buena fe, de forma atómica.
- `CrearCategoriaUseCase`: Registra una categoría (ej. U21); no permite nombres repetidos.
- `AgregarJugadorAListaBuenaFeUseCase`: Habilita a un jugador en la lista de buena fe de una inscripción (debe jugar en el club de la inscripción).
- `ListarClubesUsuarioUseCase`, `ListarJugadoresClubUseCase`, `ListarPartidosPorClubUseCase`, `ListarCategoriasUseCase`, `ListarCompetenciasUseCase`,
  `ListarInscripcionesClubUseCase`, `ListarListaBuenaFeUseCase`: consultas.

- `EditarJugadorUseCase`, `EliminarJugadorUseCase` y `FusionarJugadoresUseCase` (US-234: junta en uno a dos que son la misma persona).

### 7.3 Partidos — *US-108, US-113 y US-114, implementada*

- `CargarPartidoUseCase`: guarda o edita el partido, los boxscores, los cuartos y los totales. Si el rival no existe, lo crea en la misma transacción.
- `EliminarPartidoUseCase`, `ObtenerPartidoUseCase`, `ObtenerBoxscorePartidoUseCase`, `ObtenerTotalesPartidoUseCase`.
- `ListarLideresClubUseCase`: los totales de cada jugador del club y sus últimos 5 puntajes, para Inicio, Jugadores y la ficha.
- `ObtenerBoxscoreJugadorUseCase`: una fila por partido, para la ficha.

### 7.4 Importación — *US-206 a US-217, implementada*

- `ImportarListaBuenaFeUseCase` e `ImportarPlanillaPartidoUseCase`. Los dos tienen `preview()`, que muestra qué va a pasar sin guardar, y `confirmar()`.

---

## 8. Funcionalidades de la Interfaz Gráfica

El front sigue estas premisas (detalle en [16-front-nextjs.md](16-front-nextjs.md)):

1. **Navegación por rutas:** cada pantalla tiene una ruta (`/login`, `/inicio`, `/partidos/ver`...) y la da la carpeta de `web/app/`. La **ruta protegida** la
   resuelven `MarcoInterno` (lleva al login si no hay sesión) y `MarcoAcceso` (lleva a Inicio si la hay), y la API la exige de nuevo con `exigir_sesion`.
2. **Errores junto al formulario:** los errores de la API se muestran debajo del formulario que los causó (`AvisoError`), sin traceback y sin cerrar la app. Un bug muestra
   un mensaje genérico y deja el traceback en `~/.statspro/logs/app.log`.
3. **Las reglas están en los casos de uso:** la pantalla arma el pedido y la API decide si vale. El front sí calcula lo que solo se muestra: promedios, racha, puesto en el equipo y marcador en vivo.
4. **Manejo de Sesión:** vive en memoria, en un solo `SessionManager` mientras la API está prendida (US-105). Con "Recordarme" se guarda también en `~/.statspro/session.json` y se restaura al abrir la app,
   junto con el club activo (US-106).
5. **Club activo a la vista:** todas las pantallas internas usan la misma barra superior (`BarraSuperior`), que muestra el club activo.

---

## 9. Manejo de la Base de Datos y Persistencia

Para gestionar SQLite de forma profesional, se separa la **gestión de la conexión** de la **lógica de datos (CRUD)**.

### 9.1 El SQLiteManager (Infraestructura)

Esta clase (`infraestructura/persistencia/database_manager.py`) es la responsable del ciclo de vida del archivo de base de datos.

- **Responsabilidad:** Crear el archivo `.db`, activar `Foreign Keys` (importante en SQLite), aplicar las migraciones (`sql/migrations/`) y `views.sql`, y proveer el objeto de conexión.
- **API:** `connect()`, `inicializar_schema()`, `cargar_seed()`, `limpieza()`, `close_connection()`.

```python
manager = SQLiteManager(r.DB_FILE, r.MIGRATIONS_DIR, r.VISTA_SQL)
conexion = manager.connect()      # activa PRAGMA foreign_keys = ON y row_factory = sqlite3.Row
manager.inicializar_schema()      # aplica las migraciones pendientes y luego views.sql
```

!!! warning "La base se migra en cada arranque"
    La API llama a `inicializar_schema()` **cada vez que se abre la app**, antes del primer pedido. Eso aplica las migraciones pendientes, cada una una sola vez,
    y las reglas de la guía [12-como-agregar-una-migracion.md](12-como-agregar-una-migracion.md) impiden que borren datos. Las vistas sí se recrean en cada arranque (`DROP VIEW` + `CREATE VIEW`),
    lo cual es seguro porque una vista no guarda datos y así siempre queda con su definición más reciente.

### 9.2 Repositorios Especializados (S.R.P.)

En lugar de una sola clase con todos los CRUD, hay un repositorio por cada **Agregado** o **Entidad Principal**. Todos reciben la conexión del `SQLiteManager`.

- `SqliteUsuarioRepositorio`: Maneja solo la tabla `usuario`.
- `SqliteClubRepositorio`: Maneja `club` y la relación `usuarioClub`.
- `SqliteJugadorRepositorio`: Maneja `jugador` y su historial en clubes (`jugadorClub`). Al fusionar dos jugadores, también mueve sus partidos y listas.
- `SqliteCompetenciaRepositorio`: Maneja `competencia`, `categoria`, `competenciaCategoria`, `inscripcion`, `listaBuenaFe` y `jugadorListaBuenaFe`.
- `SqlitePartidoRepositorio`: Maneja `partido`, `partidoCuarto`, `jugadorPartido` y `estadisticaEquipoPartido`.

**¿Por qué separarlos?**

1. **Mantenibilidad:** Si cambias la lógica de cómo se guarda un Partido, no rompes por error el registro de Usuarios.
2. **Inyección Selectiva:** Un Caso de Uso como `RegistrarJugadorUseCase` solo recibe el `JugadorRepositorio`, no tiene acceso a las funciones de `Login` o `Partidos`. Esto hace el sistema mucho más seguro.

---

## 10. Ciclo de Vida de la Aplicación (Orquestación)

`main.py` solo llama a `ejecutar()` de `infraestructura/escritorio.py`. Esa función arma la app en este orden:

1. Comprueba que haya WebView2 (en Windows) y que exista el front compilado (`web/out/`, la constante `FRONT_DIR` de `config/rutas.py`).
2. Crea el token del arranque y la API, con la base y la sesión de `~/.statspro/` (`contexto_de_escritorio()`).
3. Levanta la API en otro hilo (`ServidorLocal`), con el front montado en la misma dirección (`agregar_front`).
4. Abre la ventana con la dirección `http://127.0.0.1:<puerto>/#t=<token>` y bloquea hasta que se cierra.

```python
token = generar_token()
api = crear_api(contexto_de_escritorio(), token)
with ServidorLocal(agregar_front(api, Path(r.FRONT_DIR))) as servidor:
    abrir_ventana(url_de_entrada(servidor.url, token))   # bloquea hasta que se cierra la ventana
```

Al entrar al `with`, `ServidorLocal` espera a que uvicorn atienda. Antes de eso corre el *lifespan* de `api/app.py`: migra la base (`inicializar_schema()`), recrea las vistas y restaura la sesión recordada (`restaurar_sesion`, de `composicion.py`). Si eso falla, la app no abre y el usuario ve el motivo. Al salir del `with` el servidor se cierra, aunque la ventana haya fallado.

Las dependencias no se arman una sola vez al arrancar: `obtener_deps` (en `api/contexto.py`) abre una conexión por pedido y llama a `armar_dependencias` (`composicion.py`), que arma repositorios y casos de uso sobre esa conexión. Así cada pedido tiene su propia transacción (ver la guía 15, sección 6).

Para desarrollar, `make api` levanta solo la API, con la documentación en `/docs`, y `make web` la levanta junto con `next dev` (ver la guía 16).
