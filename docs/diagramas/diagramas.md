# Diagramas

Cómo está armado StatsPro en la v1.2.0, en dibujos. Los nombres son los del código. La explicación de cada capa está en
[04-arquitectura.md](../info_modulo/04-arquitectura.md).

1. [Las capas](#1-las-capas)
2. [El recorrido de un pedido](#2-el-recorrido-de-un-pedido)
3. [El arranque](#3-el-arranque)
4. [Las entidades del dominio](#4-las-entidades-del-dominio)
5. [Los repositorios](#5-los-repositorios)
6. [Importar una planilla](#6-importar-una-planilla)
7. [La base de datos](#7-la-base-de-datos)
8. [Las vistas](#8-las-vistas)
9. [Las pantallas](#9-las-pantallas)

---

## 1. Las capas

Las flechas dicen quién conoce a quién. Ninguna sale del dominio: por eso se puede cambiar la interfaz o la base sin
tocarlo.

```mermaid
flowchart TB
    subgraph VENTANA["Ventana de escritorio (pywebview)"]
        WEB["web/<br/>Next.js, compilado a archivos"]
    end
    subgraph INFRA["src/infraestructura"]
        API["api/<br/>FastAPI"]
        COMP["composicion.py<br/>arma las dependencias"]
        REPO["repositorios/<br/>Sqlite...Repositorio"]
        INGEST["ingest/<br/>lectores de Excel y PDF"]
        PERS["persistencia/<br/>conexion, migraciones, copias, sesion"]
        SEG["security/<br/>Pbkdf2PasswordHasher"]
    end
    subgraph APP["src/aplicacion"]
        UC["casos_uso/"]
        SERV["servicios/"]
        DTO["dtos/"]
    end
    subgraph DOM["src/dominio"]
        ENT["entidades/"]
        CON["repositorios/<br/>contratos ABC"]
        EXC["exceptions.py"]
    end
    DB[("SQLite<br/>estadisticas.db")]

    WEB -->|"HTTP + JSON"| API
    API --> COMP
    API --> UC
    API --> INGEST
    COMP --> REPO
    COMP --> UC
    COMP --> SEG
    UC --> SERV
    UC --> DTO
    UC --> CON
    UC --> ENT
    UC --> EXC
    INGEST --> DTO
    REPO -.->|"implementa"| CON
    REPO --> DB
    PERS --> DB
```

---

## 2. El recorrido de un pedido

Ejemplo: abrir **Inicio** pide los líderes del club. Cada pedido abre su propia conexión y la cierra al terminar.

```mermaid
sequenceDiagram
    participant P as Pantalla (useLideres)
    participant M as Middlewares
    participant R as listar_lideres
    participant D as obtener_deps
    participant U as ListarLideresClubUseCase
    participant B as SqlitePartidoRepositorio
    participant S as SQLite

    P->>M: GET /api/clubes/7/lideres + token
    M->>M: valida el token y abre la accion del log
    M->>D: exige una sesion y arma las dependencias
    D->>S: abre la conexion
    M->>R: llama al endpoint
    R->>U: ejecutar(7)
    U->>B: lideres_por_club(7)
    B->>S: v_lideres_club y los ultimos 5 puntajes
    S-->>B: filas
    B-->>U: lista de LiderClub
    U-->>R: lista de LiderClubDTO
    D->>S: cierra la conexion
    R-->>P: JSON
```

Si el caso de uso lanza un `ErrorDeDominio`, `api/errores.py` lo convierte en una respuesta 4xx con su mensaje.

---

## 3. El arranque

```mermaid
flowchart LR
    MAIN["main.py"] --> EJ["escritorio.ejecutar()"]
    EJ --> CHK["comprueba WebView2<br/>y web/out"]
    CHK --> TOK["genera el token"]
    TOK --> SRV["ServidorLocal<br/>API + front en otro hilo"]
    SRV --> MIG["copia la base si hay<br/>migraciones pendientes"]
    MIG --> YOYO["aplica las migraciones<br/>y recrea las vistas"]
    YOYO --> SES["restaura la sesion recordada"]
    SES --> VEN["abre la ventana"]
```

---

## 4. Las entidades del dominio

Están en `src/dominio/entidades/` y validan sus datos al construirse. El signo `?` marca lo que puede faltar. Los ids se
guardan como números: las líneas dicen qué id apunta a quién.

```mermaid
classDiagram
    Usuario "1" --> "*" UsuarioClub
    Club "1" --> "*" UsuarioClub
    Jugador "1" --> "*" JugadorClub
    Club "1" --> "*" JugadorClub
    Club "1" --> "*" Inscripcion
    Competencia "1" --> "*" Inscripcion
    Categoria "1" --> "*" Inscripcion
    Inscripcion "1" --> "1" ListaBuenaFe
    ListaBuenaFe "1" --> "*" JugadorListaBuenaFe
    Jugador "1" --> "*" JugadorListaBuenaFe
    Competencia "1" --> "*" Partido
    Categoria "1" --> "*" Partido
    Club "2" --> "*" Partido : local y visitante
    Partido "1" --> "*" PartidoCuarto
    Partido "1" --> "*" JugadorPartido
    Jugador "1" --> "*" JugadorPartido
    Partido "1" --> "*" EstadisticaEquipo

    class Usuario {
        +str nombre
        +str email
        +str password_hash
        +int? idUsuario
    }
    class Club {
        +str nombre
        +int? idClub
    }
    class UsuarioClub {
        +str rol
        +int? idUsuario
        +int? idClub
    }
    class Jugador {
        +str nombre
        +str apellido
        +int? anioNacimiento
        +int? idJugador
    }
    class JugadorClub {
        +str fechaDesde
        +str? fechaHasta
        +int? idJugador
        +int? idClub
    }
    class Competencia {
        +str nombre
        +int anio
        +str? tipo
        +int? idCompetencia
    }
    class Categoria {
        +str nombre
        +int? idCategoria
    }
    class Inscripcion {
        +int idClub
        +int idCategoria
        +int idCompetencia
        +int? idInscripcion
    }
    class ListaBuenaFe {
        +str fechaPresentacion
        +int idInscripcion
        +int? idListaBuenaFe
    }
    class JugadorListaBuenaFe {
        +int idJugador
        +int idListaBuenaFe
    }
    class PartidoCuarto {
        +int idClub
        +int nroCuarto
        +int puntos
        +int? idPartido
    }
    class Partido {
        +str fecha
        +str? estadio
        +int idCompetencia
        +int idCategoria
        +int idClubLocal
        +int idClubVisitante
        +int? idPartido
    }
    class JugadorPartido {
        +int idJugador
        +int idPartido
        +int idClub
        +float minutosJugados
        +int puntos
        +int t2c
        +int t2l
        +int t3c
        +int t3l
        +int t1c
        +int t1l
        +int rebotesDef
        +int rebotesOf
        +int asistencias
        +int recuperos
        +int perdidas
        +int taponesRecibidos
        +int taponesRealizados
        +int faltasRecibidas
        +int faltasCometidas
        +str? dorsal
        +bool? titular
        +int? valoracion
        +int? masMenos
    }
    class EstadisticaEquipo {
        +int idClub
        +int puntos
        +int t2c
        +int t2l
        +int t3c
        +int t3l
        +int t1c
        +int t1l
        +int rebotesDef
        +int rebotesOf
        +int asistencias
        +int recuperos
        +int perdidas
        +int taponesRecibidos
        +int taponesRealizados
        +int faltasRecibidas
        +int faltasCometidas
        +int? idPartido
    }
```

Hay dos grupos más, sin validación:

- **Modelos de lectura:** lo que devuelven las consultas, ya con nombres. Son `PartidoResumen`, `BoxscoreFila`, `TotalesEquipoFila`, `LiderClub`, `JugadorConClub`.
- **Altas del rival:** `AltaPlantelRival` y `JugadorRivalNuevo` llevan lo que hay que crear junto con un partido.

---

## 5. Los repositorios

Cada contrato está en `src/dominio/repositorios/` y tiene una implementación en `src/infraestructura/repositorios/`. Los
casos de uso reciben el contrato, y por eso en los tests se les puede pasar uno falso.

```mermaid
classDiagram
    UsuarioRepositorio <|.. SqliteUsuarioRepositorio
    ClubRepositorio <|.. SqliteClubRepositorio
    JugadorRepositorio <|.. SqliteJugadorRepositorio
    CompetenciaRepositorio <|.. SqliteCompetenciaRepositorio
    PartidoRepositorio <|.. SqlitePartidoRepositorio

    class UsuarioRepositorio {
        <<interface>>
        +encontrar_por_mail(email) Usuario?
        +encontrar_por_id(id) Usuario?
        +guardar(us_aux) Usuario?
    }
    class ClubRepositorio {
        <<interface>>
        +buscar_por_id_usuario(id_usuario) List~Club~?
        +buscar_por_id(id_club) Club?
        +buscar_por_nombre(nombre) List~Club~?
        +listar_todos() List~Club~
        +guardar(club) Club?
        +guardar_con_entrenador(club, id_usuario, rol) Club?
        +link_user_to_club(us_club) UsuarioClub?
        +listar_sin_usuario() List~Club~
        +actualizar(club) Club?
        +eliminar(id_club) bool
        +tiene_partidos(id_club) bool
        +tiene_usuarios(id_club) bool
    }
    class JugadorRepositorio {
        <<interface>>
        +buscar_por_id(id_jugador) Jugador?
        +buscar_por_club(idClub) List~Jugador~?
        +listar_conocidos_del_club(id_club) List~Jugador~
        +buscar_por_nombre(texto) List~Jugador~
        +guardar(jugador) Jugador?
        +actualizar(jugador) Jugador?
        +jugador_en_uso(id_jugador) bool
        +eliminar(id_jugador) bool
        +link_to_club(jc) JugadorClub?
        +club_activo(id_jugador) Club?
        +historial_vinculos(id_jugador) List~JugadorClub~
        +cerrar_vinculo(id_jugador, fecha_hasta) JugadorClub?
        +listar_con_club_actual() List~JugadorConClub~
        +partidos_en_comun(id_jugador, id_otro) List~str~
        +contar_a_mover(id_queda, id_absorbido) Tuple
        +fusionar(id_queda, id_absorbido, vinculos)
    }
    class CompetenciaRepositorio {
        <<interface>>
        +guardar_competencia(compe) Competencia?
        +guardar_competencia_con_categorias(compe, idCategorias) Competencia?
        +buscar_competencia_por_id(idCompetencia) Competencia?
        +obtener_todas_competencias() List~Competencia~
        +guardar_categoria(cat) Categoria?
        +obtener_categorias() List~Categoria~
        +habilitar_categoria(idCompetencia, idCategoria) bool
        +obtener_categorias_de_competencia(idCompetencia) List~Categoria~
        +quitar_categoria(idCompetencia, idCategoria) bool
        +tiene_inscripciones(idCompetencia, idCategoria) bool
        +guardar_inscripcion(inscripcion) Inscripcion?
        +inscribir_con_lista(inscripcion, fecha_presentacion) tuple[Inscripcion, ListaBuenaFe~?
        +buscar_inscripcion_por_id(idInscripcion) Inscripcion?
        +obtener_inscripciones_por_club(idClub) List~Inscripcion~
        +guardar_lista_buena_fe(listaBF) ListaBuenaFe?
        +obtener_lista_por_inscripcion(idInscripcion) ListaBuenaFe?
        +agregar_jugador_lista(idJugador, idListaBuenaFe) JugadorListaBuenaFe?
        +obtener_jugadores_lista(idListaBuenaFe) List~JugadorListaBuenaFe~
        +quitar_jugador_lista(idJugador, idListaBuenaFe) bool
        +competencia_tiene_inscripciones(idCompetencia) bool
        +competencia_tiene_partidos(idCompetencia) bool
        +eliminar_competencia(idCompetencia) bool
        +categoria_en_uso(idCategoria) bool
        +eliminar_categoria(idCategoria) bool
        +inscripcion_tiene_partidos(idInscripcion) bool
        +eliminar_inscripcion(idInscripcion) bool
        +vaciar_lista_buena_fe(idListaBuenaFe) bool
    }
    class PartidoRepositorio {
        <<interface>>
        +buscar_por_club(id_club) List~Partido~?
        +buscar_por_id(idPartido) Partido?
        +save_with_boxscore(partido, boxscore, cuartos, totales) tuple[Partido, List~JugadorPartido~~?
        +eliminar(id_partido) bool
        +cuartos_por_partido(id_partido) List~PartidoCuarto~
        +resumen_por_club(id_club) List~PartidoResumen~
        +boxscore_por_partido(id_partido) List~BoxscoreFila~
        +boxscore_por_jugador(id_jugador) List~BoxscoreFila~
        +totales_por_partido(id_partido) List~TotalesEquipoFila~
        +lideres_por_club(id_club) List~LiderClub~
    }
```

Qué tablas escribe cada uno:

```mermaid
flowchart LR
    RU["SqliteUsuarioRepositorio"] --> usuario
    RC["SqliteClubRepositorio"] --> club
    RC --> usuarioClub
    RJ["SqliteJugadorRepositorio"] --> jugador
    RJ --> jugadorClub
    RCO["SqliteCompetenciaRepositorio"] --> competencia
    RCO --> categoria
    RCO --> competenciaCategoria
    RCO --> inscripcion
    RCO --> listaBuenaFe
    RCO --> jugadorListaBuenaFe
    RP["SqlitePartidoRepositorio"] --> partido
    RP --> partidoCuarto
    RP --> jugadorPartido
    RP --> estadisticaEquipoPartido
```

Hay dos excepciones. `SqliteJugadorRepositorio` también mueve partidos y listas al fusionar dos jugadores, y
`SqliteClubRepositorio` borra las inscripciones y los vínculos de un club que se elimina. Cuando un partido
crea a su rival, `CargarPartidoUseCase` usa los cuatro repositorios dentro de una sola `UnidadDeTrabajo`: se guarda todo o
nada.

---

## 6. Importar una planilla

Primero se lee y se muestra; recién al confirmar se guarda.

```mermaid
flowchart TB
    ARCH["Planilla de Gesdeportiva<br/>.xlsx o .pdf"] --> LEC["ingest/lectores.py<br/>elige el lector"]
    LEC --> DTO["PlanillaPartidoDTO"]
    DTO --> PRE["ImportarPlanillaPartidoUseCase<br/>.preview()"]
    PRE --> IDENT["identifica a los jugadores<br/>y compara los TOTALES"]
    IDENT --> REV{"¿Falta decidir algo?"}
    REV -->|"sí"| DEC["el usuario elige<br/>en la pantalla"]
    REV -->|"no"| CONF[".confirmar()"]
    DEC --> CONF
    CONF --> TX["una sola transacción:<br/>clubes, listas, jugadores,<br/>partido y boxscore"]
    TX --> DB[("SQLite")]
```

El listado de jugadores de la CAB sigue el mismo camino, con `ImportarListaBuenaFeUseCase`.

---

## 7. La base de datos

El esquema que dejan las migraciones de `src/infraestructura/persistencia/sql/migrations/`. Al lado de cada línea va la
columna que hace de clave foránea.

```mermaid
erDiagram
    usuario {
        integer idUsuario PK
        text nombre
        text email
        text contrasenia
    }
    club {
        integer idCLub PK
        text nombre
    }
    usuarioClub {
        integer idUsuario PK,FK
        integer idClub PK,FK
        text rolEntrenador
    }
    jugador {
        integer idJugador PK
        text nombre
        text apellido
        integer anioNacimiento
    }
    jugadorClub {
        integer idJugador PK,FK
        integer idClub PK,FK
        text fechaDesde PK
        text fechaHasta
    }
    competencia {
        integer idCompetencia PK
        text nombre
        integer anio
        text tipo
    }
    categoria {
        integer idCategoria PK
        text nombre
    }
    competenciaCategoria {
        integer idCompetencia PK,FK
        integer idCategoria PK,FK
    }
    inscripcion {
        integer idInscripcion PK
        integer idClub FK
        integer idCategoria FK
        integer idCompetencia FK
    }
    listaBuenaFe {
        integer idListaBuenaFe PK
        text fechaPresentacion
        integer idInscripcion FK
    }
    jugadorListaBuenaFe {
        integer idJugador PK,FK
        integer idListaBuenaFe PK,FK
    }
    partido {
        integer idPartido PK
        text fecha
        text estadio
        integer idCompetencia FK
        integer idCategoria FK
        integer idClubLocal FK
        integer idClubVisitante FK
    }
    partidoCuarto {
        integer idPartido PK,FK
        integer idClub PK,FK
        integer nroCuarto PK
        integer puntos
    }
    estadisticaEquipoPartido {
        integer idPartido PK,FK
        integer idClub PK,FK
        integer puntos
        integer T2C
        integer T2L
        integer T3C
        integer T3L
        integer T1C
        integer T1L
        integer rebotesDef
        integer rebotesOf
        integer asistencias
        integer recuperos
        integer perdidas
        integer taponesRecibidos
        integer taponesRealizados
        integer faltasRecibidas
        integer faltasCometidas
    }
    sync_outbox {
        integer id PK
        text tabla
        text sync_id
        text operacion
        text creado_en
        text enviado_en
    }
    sync_estado {
        text clave PK
        text valor
        text actualizado_en
    }
    jugadorPartido {
        integer idJugador PK,FK
        integer idPartido PK,FK
        integer idClub FK
        real minutosJugados
        integer puntos
        integer T2C
        integer T2L
        integer T3C
        integer T3L
        integer T1C
        integer T1L
        integer rebotesDef
        integer rebotesOf
        integer asistencias
        integer recuperos
        integer perdidas
        integer taponesRecibidos
        integer taponesRealizados
        integer faltasRecibidas
        integer faltasCometidas
        text dorsal
        integer titular
        integer valoracion
        integer masMenos
    }

    club ||--o{ usuarioClub : idClub
    usuario ||--o{ usuarioClub : idUsuario
    club ||--o{ jugadorClub : idClub
    jugador ||--o{ jugadorClub : idJugador
    categoria ||--o{ competenciaCategoria : idCategoria
    competencia ||--o{ competenciaCategoria : idCompetencia
    competencia ||--o{ inscripcion : idCompetencia
    categoria ||--o{ inscripcion : idCategoria
    club ||--o{ inscripcion : idClub
    inscripcion ||--|| listaBuenaFe : idInscripcion
    listaBuenaFe ||--o{ jugadorListaBuenaFe : idListaBuenaFe
    jugador ||--o{ jugadorListaBuenaFe : idJugador
    club ||--o{ partido : idClubVisitante
    club ||--o{ partido : idClubLocal
    categoria ||--o{ partido : idCategoria
    competencia ||--o{ partido : idCompetencia
    club ||--o{ partidoCuarto : idClub
    partido ||--o{ partidoCuarto : idPartido
    club ||--o{ estadisticaEquipoPartido : idClub
    partido ||--o{ estadisticaEquipoPartido : idPartido
    club ||--o{ jugadorPartido : idClub
    partido ||--o{ jugadorPartido : idPartido
    jugador ||--o{ jugadorPartido : idJugador
```

- **Columnas que no se dibujan:** `club`, `jugador`, `competencia`, `categoria`, `partido`, `partidoCuarto`, `estadisticaEquipoPartido`, `jugadorPartido` también tienen `sync_id`, `updated_at` y `deleted_at`.
  Preparan la sincronización (ADR-012), que todavía no existe. `sync_outbox` ya anota cada cambio y `sync_estado` espera.
- **Borrar es marcar:** en esas tablas, eliminar completa `deleted_at`, y las consultas saltean esas filas.
- **Un partido no guarda su resultado:** sale de sumar `jugadorPartido` o de `estadisticaEquipoPartido`.
- **yoyo-migrations** agrega sus propias tablas, para saber qué migraciones ya corrieron.

---

## 8. Las vistas

`views.sql` las vuelve a crear en cada arranque. El detalle está en [08-vistas-sql.md](../info_modulo/08-vistas-sql.md).

```mermaid
flowchart LR
    JP["jugadorPartido"] --> T["v_totales_equipo_partido"]
    EE["estadisticaEquipoPartido"] --> T
    T --> R["v_partidos_resumen"]
    JP --> B["v_boxscore_completo"]
    JP --> L["v_lideres_club"]
    JP --> TT["v_jugador_totales_temporada"]
    LB["inscripcion, listaBuenaFe<br/>y jugadorListaBuenaFe"] --> LD["v_listas_detalle"]
    R --> P1["Inicio, Partidos y ficha"]
    T --> P2["Totales por equipo"]
    B --> P3["Boxscore y ficha"]
    L --> P4["Inicio, Jugadores y ficha"]
```

`v_jugador_totales_temporada` y `v_listas_detalle` todavía no las usa ninguna pantalla.

---

## 9. Las pantallas

Cada una es una carpeta de `web/app/`. La guía se abre desde la barra o desde el login.

```mermaid
flowchart LR
    LOGIN["/login"] --> INICIO["/inicio"]
    REG["/registro"] --> INICIO
    INICIO --> VER["/partidos/ver"]
    INICIO --> CARGAR["/partidos/cargar"]
    INICIO --> FICHA["/jugadores/ver"]
    PART["/partidos"] --> VER
    PART --> CARGAR
    VER --> EDIT["/partidos/editar"]
    VER --> FICHA
    FICHA --> VER
    JUG["/jugadores"] --> FICHA
    IMP["/partidos/importar"]
    CLUB["/clubes"]
    subgraph TORNEOS["Torneos"]
        COMPE["/competencias"]
        CATE["/categorias"]
        INSC["/inscripciones"]
        LIST["/listas"]
    end
```

El menú lleva a Inicio, Partidos, Jugadores, Torneos, Importar planilla y Mis clubes desde cualquier pantalla interna.
