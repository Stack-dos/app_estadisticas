# RUNBOOK — cómo operar StatsPro Basketball

Un *runbook* es la guía práctica de **cómo se usa y se mantiene** algo: qué comandos correr, qué esperar como resultado y qué hacer cuando algo falla. Este documento cubre cómo abrir la
aplicación, la base de datos, los tests y las herramientas de calidad. Para entender **por qué** el código está organizado como está, ver
[docs/info_modulo/04-arquitectura.md](docs/info_modulo/04-arquitectura.md); para la interfaz gráfica, [docs/info_modulo/16-front-nextjs.md](docs/info_modulo/16-front-nextjs.md).

## Índice

1. [Requisitos e instalación](#1-requisitos-e-instalación)
2. [Cómo abrir la aplicación](#2-cómo-abrir-la-aplicación)
3. [Qué se puede hacer hoy](#3-qué-se-puede-hacer-hoy)
4. [Errores](#4-errores)
5. [La base de datos y los logs](#5-la-base-de-datos-y-los-logs)
6. [Tests, calidad de código y seguridad](#6-tests-calidad-de-código-y-seguridad)
7. [Docker](#7-docker)
8. [Manejo de dependencias](#8-manejo-de-dependencias)
9. [Problemas frecuentes](#9-problemas-frecuentes)
10. [Qué todavía no se puede hacer](#10-qué-todavía-no-se-puede-hacer)
11. [Sacar una versión](#11-sacar-una-versión)

---

## 1. Requisitos e instalación

**Necesitás:**

- **Git**, para clonar el repositorio.
- **[uv](https://docs.astral.sh/uv/)**, la herramienta que instala Python y las dependencias del proyecto. Reemplaza a `pip` y a `python -m venv`: crea el entorno virtual y instala las versiones exactas
  de cada librería (las fijadas en `uv.lock`) con un solo comando. Si no tenés Python ≥ 3.12, uv lo descarga solo.
- **Node 24.15 o más nuevo**, para compilar la interfaz (`web/`).
- *(Opcional)* **Docker**, solo si querés correr los tests en un contenedor.

**Instalar uv** (una sola vez):

```bash
# Windows
winget install --id=astral-sh.uv -e

# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Instalar el proyecto:**

```bash
git clone https://github.com/nicopinera/app_estadisticas.git
cd app_estadisticas
uv sync
cd web && npm ci && npm run build
```

`uv sync` lee `pyproject.toml` y `uv.lock`, crea la carpeta `.venv/` con Python y deja instaladas **todas** las dependencias (las de la app y las de desarrollo: pytest, ruff, mypy).
No hace falta activar el entorno: cada comando se antepone con `uv run`, que usa ese entorno automáticamente.

Para verificar que quedó bien:

```bash
uv run pytest -q
```

---

## 2. Cómo abrir la aplicación

Desde la **raíz del repositorio**:

```bash
make app                       # compila la interfaz y abre la aplicación completa, sobre tus datos REALES
make app_copia                 # lo mismo, sobre una COPIA de tus datos
uv run python src/main.py      # abre la aplicación sobre tus datos reales (usa la última interfaz compilada)
```

Las tres abren la misma ventana que la app instalada. El programa queda corriendo hasta que se cierra la ventana.

- **`make app` usa tus datos reales.** Cerrá antes la StatsPro instalada: las dos usarían la misma base. Si la rama trae una migración, la
  aplica a tu base (antes guarda una copia en `~/.statspro/backups/`) y la app instalada, más vieja, podría no abrirla.
- **`make app_copia` es para probar sin miedo.** Copia `~/.statspro/` a una carpeta temporal (la dirección sale en la terminal) y trabaja ahí: podés
  cargar, editar y borrar. La copia se rehace cada vez que lo corrés, así que lo que hagas se pierde. Sin `make`:
  `cd web && npm run build && cd .. && uv run python empaquetado/probar.py`.
- **La interfaz se compila aparte:** si cambiaste algo en `web/` y no lo ves, falta `npm run build` (`make app` y `make app_copia` ya lo hacen).
- **Primera vez:** la base de datos (`~/.statspro/estadisticas.db`, en la carpeta de tu usuario; ver la sección 5) se crea sola, con todas sus tablas.
- **Linux:** la ventana usa GTK y WebKit del sistema: `sudo apt install gir1.2-gtk-3.0 gir1.2-webkit2-4.1`, y para que `uv sync` compile PyGObject,
  `gcc pkg-config libcairo2-dev libgirepository-2.0-dev` (Ubuntu 24.04 o más nuevo).
- **Desde WSL:** hace falta WSLg (el soporte gráfico de WSL en Windows 11). Si la ventana no aparece, abrí la app desde Windows, con su propio entorno (ver la sección 9).

**Como comando instalado (opcional):** para abrirla desde cualquier carpeta, instalala en modo editable desde la raíz del repo:

```bash
uv tool install --editable .     # deja disponible el comando "statspro"
statspro                         # abre la aplicación
uv tool uninstall statspro-basketball   # para quitarlo
```

Al ser editable, usa el código de esta carpeta y la **misma** base que `uv run` (`~/.statspro/estadisticas.db`). Si usás la carpeta desde Windows y WSL, instalalo en uno solo de los dos.

**Sin Python ni el repo:** cada versión publicada trae un instalador de Windows, un `.zip` portable y un `.deb` de Linux (sección 11).

---

### La API local

La interfaz habla con una API que corre en la misma PC. La app la levanta sola; para probarla aparte:

```bash
make api        # o: cd src && uv run python -m infraestructura.api.servidor
```

Imprime la dirección, que cambia en cada arranque, y el **token**. En `/docs` está la documentación interactiva: apretá **Authorize**, pegá el token
y probá cada endpoint con "Try it out". **Trabaja sobre tu base real** (`~/.statspro/estadisticas.db`): lo que crees o borres ahí queda. Cómo funciona,
en [docs/info_modulo/15-api-local-fastapi.md](docs/info_modulo/15-api-local-fastapi.md).

### La interfaz en el navegador, para desarrollar

```bash
cd web && npm ci && cd ..   # la primera vez (Node 24.15 o más nuevo)
make web                    # o: cd src && uv run python -m infraestructura.api.desarrollo
```

Levanta la API y el front juntos, con recarga al guardar, e imprime la dirección para abrir en el navegador; el token ya va adentro. **Usa tu base real**, igual que `make api`.
Cómo funciona, en [docs/info_modulo/16-front-nextjs.md](docs/info_modulo/16-front-nextjs.md).

## 3. Qué se puede hacer hoy

1. **Crear una cuenta:** en "Crear cuenta", completar nombre, email y contraseña (mínimo 6 caracteres). Al registrarse, la sesión queda iniciada.
2. **Iniciar sesión:** con el email y la contraseña. Enter en el campo de la contraseña equivale a apretar el botón.
   - **"Recordarme":** si la marcás, al cerrar y volver a abrir la app entrás directo, con el mismo club activo. Si no la marcás, al cerrar la ventana la sesión se pierde.
3. **Crear clubes y elegir con cuál trabajar:** "Mis clubes", en el menú. Ahí se crea un club **propio** (queda vinculado a tu usuario) y "Usar este club"
   lo deja como **club activo**, que se ve siempre en la barra superior. Los rivales **no** se crean acá: se escriben al cargar el partido.
   Cada club se ve con un escudo con sus iniciales y un resumen ("2 categorías · 14 jugadores").
   Abajo, **"Clubes rivales"** lista los clubes que se crearon al cargar partidos: se pueden **renombrar** (si escribiste "Pezca") y **eliminar** si todavía no tienen partidos.
4. **Inicio:** con club activo muestra el último partido en un estadio, con su resultado y sus cuartos, y botones para abrirlo o cargar otro. Abajo, la racha, los ganados y perdidos y los puntos a favor y en contra; los promedios de los 5 primeros y los 5 partidos anteriores; los totales acumulados y los gráficos de tiro.
5. **Jugadores:** un buscador (filtra mientras escribís) y **"Del club" / "En todos los clubes"**. "Del club" es tu plantel, con los partidos, minutos, puntos, rebotes y asistencias por partido de cada uno, sus últimos 5 puntajes, e íconos para editar, dar de baja (pide la fecha) y eliminar (solo si no tiene partidos ni listas). Si hay jugadores que podrían ser la misma persona (se llaman igual o, en el mismo club, parecido), arriba de la tabla aparece **"Posibles duplicados"** para fusionarlos. "En todos los clubes" muestra a todos con su club actual: ahí se fusiona a cualquiera con otro y se eliminan los que quedaron **sin club**. "Nuevo jugador" abre un diálogo; si ya hay alguien con ese nombre avisa en qué club está y, si está **sin club**, ofrece sumarlo en vez de duplicarlo.
   - **La ficha:** tocando un nombre se abre con sus promedios, su puesto en el equipo y tres pestañas: Resumen, Partidos y Tiro. Se filtra por temporada.
6. **Gestionar torneos (con club activo):** "Torneos", en el menú, da acceso a:
   - **Competencias:** crear competencias eligiendo sus categorías, cambiar las categorías de cada una desde su fila («Categorías»), filtrar por año o categoría y eliminar competencias sin uso.
   - **Categorías:** el catálogo común (U13, U15, Primera...): crear y eliminar las que no se usan.
   - **Inscripciones:** inscribir al club activo en una competencia y categoría habilitada (creando su lista de buena fe), filtrar por año o categoría y dar de baja inscripciones sin partidos cargados. Con **"Agregar todo el plantel a la lista"** (marcada de entrada) los jugadores del club quedan en la lista nueva sin pasar por "Listas".
   - **Listas de buena fe:** marcar varios jugadores del plantel (o «Seleccionar todos») y «Agregar seleccionados»; los que no entran se listan con el motivo. También quitar jugadores, vaciar la lista o dar de baja la inscripción.
7. **Cargar un partido:** "Partidos" → "Cargar partido". Un asistente de **tres pasos** (Datos del partido → Boxscore → Confirmar); "Siguiente" valida el paso y "Atrás" vuelve sin perder lo cargado:
   - **Paso 1, datos:** competencia y categoría (si el club tiene una sola inscripción ya viene elegida), fecha (con calendario), estadio, **rival** (elegirlo o escribirlo; si no existe se crea sin vincularlo a tu usuario) y si jugaste de local o de visitante.
   - **Paso 2, convocados:** sección plegable con las casillas de tu lista de buena fe en varias columnas; se marcan **hasta 12** y solo ellos van a la planilla. Con 12 o menos en la lista vienen todos marcados y la sección viene plegada (el título dice "Convocados: n/12"); con más, viene abierta para elegir.
   - **Tu equipo:** planilla tipo Excel con los convocados. PTS y la fila Equipo se calculan solos. **La fila de quien no jugó se deja vacía.**
   - **Rival:** «Solo totales o resultado» (una fila: si cargás los tiros, los puntos se calculan; si solo sabés el resultado, escribí los puntos) o «Boxscore por jugador» (si el rival ya tiene lista en ese torneo aparecen sus jugadores; si no, se escriben nombre y apellido y se dan de alta solos al guardar).
   - Puntos por cuarto opcionales y el marcador en vivo. Si algo está mal, el error se marca en la planilla (qué jugador y qué columna), abajo dice qué planilla revisar, y no se guarda nada.
   - **Paso 3, confirmar:** resumen con el marcador, los dos equipos y los cuartos. Con **menos de 5** jugadores tuyos o un **partido repetido** (mismo día, torneo y rival) se ve un aviso ahí mismo; "Guardar partido" guarda. **No se guarda un empate** ni más de 12 jugadores por equipo.
   - El rival escrito que no existe se crea **junto con el partido**: si el partido no se guarda, el club tampoco queda.
8. **Ver partidos:** "Partidos" lista los partidos por mes, con la categoría, el resultado y **Victoria** o **Derrota**; se filtran por club, competencia y categoría. Tocar uno abre su pantalla (`/partidos/ver?id={id}`): marcador y cuartos en el estadio, los mejores del partido, totales y un boxscore por equipo, con **"Editar partido"** (abre la carga llena con lo guardado; "Guardar cambios" lo reemplaza) y **"Eliminar partido"** (pide confirmación).
9. **Guía de uso:** el ícono de ayuda de la barra (o "¿Cómo se usa?" en el login) abre un manual corto para el entrenador. El texto está en `src/assets/guia.md`.
10. **Cerrar sesión:** el botón "Cerrar sesión" de la barra superior vuelve al login y borra la sesión recordada.

Qué hace cada caso de uso por dentro: [docs/info_modulo/03-casos-de-uso.md](docs/info_modulo/03-casos-de-uso.md).

---

## 4. Errores

| Qué ves | Qué significa | Qué hacer |
| --- | --- | --- |
| Un mensaje en rojo debajo del formulario (ej. `El email 'x' ya esta registrado`) | Un dato no cumple una regla del negocio | Corregir el dato y volver a intentar |
| `Ya existe un club llamado '...'` | El nombre de club ya está usado en esta base (sin distinguir mayúsculas), aunque sea de otro usuario | Elegir otro nombre (por ejemplo, agregando la ciudad) |
| `Email o contraseña incorrectos` | El email no existe o la contraseña no coincide (el mensaje es el mismo a propósito, para no revelar qué emails tienen cuenta) | Revisar los datos |
| `Ocurrió un error inesperado. El detalle quedó en logs/app.log.` | Un bug del programa, no un error de uso | Reportarlo junto con el archivo `logs/app.log`, que tiene el traceback completo |

La aplicación no se cierra por un error: después de cualquiera de estos mensajes se puede seguir usando.

**Errores al abrir** (la app no arranca; se ven en una ventana de error):

| Qué ves | Qué significa | Qué hacer |
| --- | --- | --- |
| `La base de datos fue actualizada por una versión más nueva de la aplicación...` | Se instaló una versión más vieja que la que ya actualizó la base (US-208). No se modificó nada | Instalar la última versión |
| `No se pudo hacer la copia de seguridad de la base antes de actualizarla...` | Una versión nueva tenía que actualizar la base y no pudo copiarla antes (sin espacio, sin permisos en `~/.statspro/backups/`). No se actualizó ni se modificó nada | Liberar espacio o revisar los permisos de la carpeta y volver a abrir |

---

## 5. La base de datos y los logs

| Qué | Dónde |
| --- | --- |
| Base de datos (SQLite) | `~/.statspro/estadisticas.db`, en la carpeta de tu usuario del sistema operativo (en Windows, `C:\Users\<usuario>\.statspro\`) |
| Logs | `~/.statspro/logs/app.log` (rota a los 10 MB, conserva 5 archivos). Una línea JSON por evento (ver abajo) |
| Copias antes de actualizar la base | `~/.statspro/backups/antes-de-migrar-*.db` (US-208): una por cada actualización de la base, se guardan las últimas 5 |
| Sesión recordada ("Recordarme") | `~/.statspro/session.json`, en la carpeta de tu usuario del sistema operativo (en Windows, `C:\Users\<usuario>\.statspro\`). Guarda id de usuario, email y club activo; nunca la contraseña |
| Otra carpeta para todo lo anterior | `STATSPRO_DATOS=<carpeta>` (variable de entorno). Es lo que usa `make app_copia` para no tocar tus datos |
| Rutas y scripts SQL | `src/config/rutas.py` y `src/infraestructura/persistencia/sql/` |

Todo lo que la app escribe vive en `~/.statspro/`, también cuando se trabaja desde el repo (US-109): instalada, la app no puede escribir en su
propia carpeta, y así una reinstalación no pisa los datos. Windows y WSL tienen carpetas de usuario distintas: cada uno tiene **su propia** base.

### Leer los logs (US-110)

Cada línea de `app.log` es un JSON:

```json
{"ts": "2026-11-27T23:10:04.512+00:00", "nivel": "INFO", "logger": "infraestructura.api.middlewares",
 "mensaje": "Fin de POST /api/clubes: 201", "correlation_id": "b92b...", "accion": "POST /api/clubes",
 "evento": "accion_fin", "estado_http": 201, "duracion_ms": 3.1}
```

- **`correlation_id`**: el mismo en todo lo que pasó por un pedido de la interfaz (API, caso de uso, repositorio). `arranque` es la acción
  especial que migra la base y recupera la sesión recordada.
- **`evento`**: `accion_inicio` / `accion_fin` (con `estado_http` y `duracion_ms`), `error_dominio`
  (WARNING), `error_inesperado` (ERROR, con `exc`), `login_ok`, `login_fallido`, `logout`, `set_active_club`,
  `partido_transaccion_inicio` / `partido_transaccion_fin`, y altas/ediciones/bajas (`club_creado`, `jugador_actualizado`...).
- Contraseñas, hashes, tokens y **emails** salen como `***`.

| Variable | Valores | Default | Para qué |
| --- | --- | --- | --- |
| `STATSPRO_LOG_SINK` | `archivo`, `consola` | `archivo` | `consola` escribe en la terminal (stderr) en vez del archivo: para mirar en vivo mientras se desarrolla |
| `STATSPRO_LOG_NIVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR` | `INFO` | `DEBUG` suma los INSERT de los repositorios |

Un valor desconocido usa el default (no impide abrir la app). Ejemplos:

```bash
STATSPRO_LOG_SINK=consola STATSPRO_LOG_NIVEL=DEBUG uv run python src/main.py   # bash / WSL
jq -c 'select(.nivel=="ERROR")' ~/.statspro/logs/app.log                       # solo errores
jq -c 'select(.correlation_id=="b92b...")' ~/.statspro/logs/app.log            # un pedido completo
```

```powershell
$env:STATSPRO_LOG_SINK="consola"; uv run python src/main.py
Get-Content ~/.statspro/logs/app.log | ConvertFrom-Json | Where-Object nivel -eq "ERROR"
Get-Content ~/.statspro/logs/app.log | ConvertFrom-Json | Where-Object accion -eq "POST /api/partidos" | Format-Table ts, evento, mensaje
```

Para reportar un bug: buscar la línea `error_inesperado`, copiar su `correlation_id` y adjuntar todas las líneas con ese id.

### Aviso de versión nueva

Al abrir, la app pregunta a GitHub (`api.github.com`) si salió una versión estable más nueva y, si hay, muestra un aviso arriba con
**Descargar** (abre la página del release en el navegador), **Omitir esta versión** y **Ahora no**. No descarga ni instala nada sola.

- Consulta **una vez por día** como máximo, en segundo plano y con 3 s de timeout: sin internet la app abre igual y no muestra nada.
- Los _pre-release_ (`-rc`) nunca avisan.
- El estado (último día consultado y versión omitida) está en `~/.statspro/aviso_version.json`. Borrarlo vuelve a consultar al
  próximo arranque.
- **Privacidad:** el pedido no lleva ningún dato del usuario, pero GitHub ve la IP (lo mismo que al abrir la página del repo).
  Para desactivarlo: `STATSPRO_SIN_AVISO_VERSION=1` (PowerShell: `$env:STATSPRO_SIN_AVISO_VERSION="1"`). Cualquier otro valor lo
  deja activo. En el log queda `Aviso de version nueva desactivado`.

- **Si tenías una base de antes (en la raíz del repo, hasta la US-109):** con la app cerrada, movela una sola vez a la carpeta nueva. Si no, la
  app arranca con una base vacía (la vieja sigue ahí, no se borra nada).

  ```bash
  mkdir -p ~/.statspro && mv estadisticas.db ~/.statspro/      # bash (Linux, WSL o Git Bash)
  ```

  ```powershell
  New-Item -ItemType Directory -Force "$HOME\.statspro" | Out-Null; Move-Item estadisticas.db "$HOME\.statspro\"   # PowerShell
  ```

  La carpeta `logs/` de la raíz ya no se usa: se puede borrar.
- **Cada arranque es seguro para los datos:** al abrirse, la app aplica solo las migraciones que faltan (US-204), y todas son aditivas: nunca borran. Antes de aplicarlas copia la base a `~/.statspro/backups/` (US-208).
- **Volver a la base de antes de una actualización:** con la aplicación cerrada, reemplazar `estadisticas.db` por la copia `antes-de-migrar-*.db` más reciente (renombrada a `estadisticas.db`) y abrir la versión de la app que la usaba. Si se abre una versión nueva, va a volver a actualizarla.
- **Hacer un backup:** copiar el archivo `estadisticas.db` con la aplicación cerrada.
- **Empezar de cero:** borrar `estadisticas.db`. Se vuelve a crear vacía la próxima vez que se abre la app. **Se pierden todos los datos.**
- **Olvidar la sesión recordada a mano:** borrar `~/.statspro/session.json` (o "Cerrar sesión" desde la app). Si el archivo se rompe o queda con un usuario que ya no
  existe en la base, la app lo ignora y pide login.
- **Mirar el contenido:** abrir `estadisticas.db` con cualquier visor de SQLite (por ejemplo [DB Browser for SQLite](https://sqlitebrowser.org/)).

**Datos de ejemplo:** si querés datos ya cargados para probar (2 clubes, 10 jugadores, 1 competencia, 2 partidos, 1 categoría), se puede cargar el *seed*. Los clubes del seed **no están vinculados a ningún usuario**: no aparecen en "Mis clubes" y no se puede crear otro con el mismo nombre.
Hacelo **solo sobre una base vacía**
(sin `estadisticas.db` o después de borrarla, ver arriba):

```bash
uv run python -c "import config.rutas as r; from infraestructura.persistencia.database_manager import SQLiteManager; m = SQLiteManager(r.DB_FILE, r.SCHEMA_SQL, r.VISTA_SQL, r.SEED_SQL); m.connect(); m.inicializar_schema(); m.cargar_seed()"
```

---

## 6. Tests, calidad de código y seguridad

Todo se ejecuta con `uv run` (o con el atajo `make` que se indica). Detalle de cómo escribir tests en [docs/info_modulo/09-testing.md](docs/info_modulo/09-testing.md).

```bash
uv run pytest                                   # toda la suite
uv run pytest tests/unit                        # solo los unitarios (no usan base de datos, son muy rápidos)
uv run pytest -k "vincular"                     # solo los tests cuyo nombre contiene "vincular"
uv run pytest -v --cov=src --cov-report=html    # con cobertura; abrir reportes_cobertura/html/index.html   (make run_test)

uv run ruff check .                             # estilo, imports y errores comunes (reglas: pyproject.toml) (make run_linter_ruf)
uv run ruff format --check .                    # avisa si algún archivo no está formateado, sin tocarlo     (make run_linter_ruf)
uv run ruff format .                            # formatea el código                                         (make corregir_linter)
uv run actionlint                               # revisa los workflows de .github/workflows/                 (make run_linter_ruf)
uv run mypy src/ --strict --explicit-package-bases   # revisión de tipos                                     (make static_check)

# Benchmarks de consultas (tests/benchmarks/): la suite normal los saltea; se corren aparte (guía: docs/info_modulo/14-benchmarks.md)
uv run pytest tests/benchmarks -m benchmark --benchmark-only
uv run pytest tests/benchmarks -m benchmark --benchmark-only -k partido   # solo los de un repositorio

# Vulnerabilidades conocidas en las dependencias: ver el comando de la sección 8
```

El front (`web/`) tiene los suyos y necesita **Node 24.15 o más nuevo**. La primera vez: `cd web && npm ci`. Después, `make web_check` corre ESLint,
TypeScript, Vitest y el build, igual que el job `web` del CI. Uno por uno: [web/README.md](web/README.md).

Estos mismos chequeos se ejecutan automáticamente en GitHub (`.github/workflows/MainAction.yml`) en cada Pull Request y en cada `push` a `main`: lint, tipos, tests en Linux, Windows y Docker,
auditoría de dependencias (`pip-audit`) y revisión de los propios workflows (`actionlint`). Los tests de Linux se repiten con **Python 3.12, 3.13 y 3.14**; Windows y Docker corren una sola vez (3.13) y mypy una sola vez (contra la 3.12). El lint incluye `ruff format --check`, y los jobs de tests prueban antes que la app importe sin errores (`python -c "import main"`, sin abrir ninguna ventana).
Un job final, `ci-ok`, queda en rojo si cualquiera de los anteriores falló: es el que se marca como obligatorio en GitHub para que un PR con el CI en rojo no se pueda mergear.
Aparte, `.github/workflows/titulo-pr.yml` exige que el **título del PR** siga Conventional Commits (`feat: ...`, `fix(gui): ...`,
`docs: ...`): al hacer _squash_, ese título es el commit que llega a la rama y de ahí sale el changelog. Si falla, se corrige el
título del PR (el chequeo se vuelve a correr solo); no hace falta otro push.
En Linux la cobertura mínima es **85 %** y el reporte HTML queda para descargar (pestaña _Actions_ → la corrida → sección _Artifacts_). Además, [Dependabot](.github/dependabot.yml) abre PR cuando hay versiones nuevas de las dependencias.

### Qué deja el CI en cada PR

- **Un comentario de resumen** (job `resumen-pr`, armado por `.github/scripts/resumen_pr.py`), que se **edita** en cada push en
  vez de sumar comentarios: semáforo de cada job, cobertura total con el **delta contra la rama base**, cobertura de las **líneas
  cambiadas** (diff-cover), tests fallidos y los más lentos, errores de ruff y mypy, la **HU vinculada** y un aviso si cambió
  `src/` sin cambiar `docs/`. En las PRs de Dependabot queda solo en la página de la corrida (su token no puede comentar).
- **Un segundo comentario con los benchmarks de consultas**, que también se edita en cada push: tiempos en dos escalas de
  datos, crecimiento, comparación con la rama base y plan de ejecución de cada consulta. Cómo leerlo y primeros resultados:
  [docs/info_modulo/14-benchmarks.md](docs/info_modulo/14-benchmarks.md).
- **Anotaciones en _Files changed_:** cada error de ruff y de mypy aparece sobre la línea del diff.
- **Dependency review:** falla si la PR agrega una dependencia con una vulnerabilidad conocida (moderada o peor).
- **Labels automáticos** (`.github/workflows/pr-meta.yml`): por capa según las carpetas que toca (`.github/labeler.yml`), y la
  épica, la US y el hito (milestone) de la HU. La HU se busca por `Closes #N` en el cuerpo o, si no está, por el número de la
  rama (`feature/us107-...` → la issue `[US-107] ...`).

El delta se calcula contra la última corrida de un push a la rama base (`main`). Si la base nunca corrió (o sus artifacts vencieron, a los 90 días), el
resumen lo dice y muestra la cobertura sin delta.

### Reglas del repositorio en GitHub

Configuradas a mano en GitHub (Settings), no en un archivo del repo (US-109):

- **Rulesets de `main` y de `develop`:** no se puede hacer push directo ni force push, ni borrar la rama; todo entra por PR. Para
  mergear, `ci-ok` y `titulo-pr` tienen que estar en verde. Lo que cambia es el método de merge que deja usar cada una (sección 11):
  - `main`: solo _merge commit_.
  - `develop`: _squash_ para las historias y _merge commit_ para traer un hotfix de `main`. GitHub no puede distinguir una PR de
    otra: hay que elegir _squash_ en el botón.
  - _Rebase_ está desactivado en todo el repositorio.
- **CodeQL** (_default setup_, Python y GitHub Actions): analiza cada PR, cada push a `main` y una vez por semana. Los hallazgos están
  en _Security → Code scanning_.

### Hooks de pre-commit (opcional)

Con [pre-commit](https://pre-commit.com/), ruff revisa y formatea los archivos **al hacer `git commit`**. Los hooks de ruff y de actionlint (este último revisa los workflows de GitHub Actions) se ejecutan con `uv run`, o sea que usan la **misma versión que fija `pyproject.toml`** (y que usa el CI): hace falta tener `uv` instalado (sección 1).

```bash
uv tool install pre-commit     # una sola vez
pre-commit install             # activa los hooks en este repositorio
make pre_commit                # (opcional) corre los hooks sobre todo el proyecto: puede modificar archivos, revisá el git diff
```

---

## 7. Docker

Corre los tests en un contenedor limpio, igual que en el CI (no depende de nada de tu máquina). Explicación completa en [docs/info_modulo/10-docker-para-tests.md](docs/info_modulo/10-docker-para-tests.md).

```bash
make docker_test
# equivale a:
docker build -f Dockerfile.test -t app-estadisticas-tests .
docker run --rm app-estadisticas-tests
```

La imagen usa Python 3.12 por defecto. Para probar con otra versión (el CI usa la 3.13):

```bash
make docker_test PYTHON_VERSION=3.13
# equivale a:
docker build -f Dockerfile.test --build-arg PYTHON_VERSION=3.13 -t app-estadisticas-tests .
```

---

## 8. Manejo de dependencias

Todas las dependencias están declaradas en **`pyproject.toml`** con **versión exacta** (`==`), y `uv.lock` fija además las versiones de todo lo que ellas instalan. Así cualquier persona (y el CI) instala exactamente lo mismo.

| Quiero… | Comando |
| --- | --- |
| Instalar todo lo del proyecto | `uv sync` |
| Agregar una librería de la app | `uv add nombre==1.2.3` |
| Agregar una herramienta de desarrollo | `uv add --dev nombre==1.2.3` |
| Actualizar una librería | cambiar la versión en `pyproject.toml` y correr `uv lock` y `uv sync` |
| Verificar que no haya vulnerabilidades conocidas | ver abajo |

```bash
uv export --frozen --no-emit-project --no-hashes -o requirements-audit.txt
uvx pip-audit -r requirements-audit.txt --no-deps --disable-pip
```

El resultado esperado es `No known vulnerabilities found`. Después de agregar o actualizar dependencias, hay que **commitear también `uv.lock`**.

---

## 9. Problemas frecuentes

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| `uv: command not found` | uv no está instalado o la terminal no se reinició | Instalar uv (sección 1) y abrir una terminal nueva |
| `ModuleNotFoundError: webview` (o `openpyxl`, `pytest`…) | Se está usando otro Python, no el entorno del proyecto | Ejecutar siempre con `uv run ...`, y `uv sync` si falta instalar |
| `AttributeError: module 'config.rutas' has no attribute 'LOG_DIR'` | Hay un paquete `config` de terceros instalado en tu Python global que tapa al del proyecto | Usar `uv run ...` (el entorno del proyecto no lo tiene) |
| `error: failed to remove file ... .venv\lib64` (o el entorno deja de andar al alternar entre Windows y WSL) | La carpeta del proyecto la usan Windows **y** WSL, y cada sistema necesita su **propio** entorno virtual: uno intenta recrear el `.venv` del otro y lo deja a medias | Que uno de los dos use un entorno fuera del proyecto: en WSL, `export UV_PROJECT_ENVIRONMENT=~/.venvs/app_estadisticas` (por ejemplo en `~/.bashrc`) y después `uv sync`. Para reparar un `.venv` roto, borrarlo **desde el mismo sistema que lo creó** y correr `uv sync` |
| La ventana dice que falta un componente de Microsoft | Windows no tiene WebView2, el navegador que va adentro de la ventana | Tocar el botón del aviso: abre la descarga de Microsoft. El instalador de StatsPro lo pone solo |
| La ventana no aparece desde WSL | WSL sin soporte gráfico (WSLg) | Abrir la app desde Windows |
| La app abre con una interfaz vieja, o avisa que falta la interfaz | No se compiló el front | `cd web && npm run build` |
| `Ocurrió un error inesperado` en un formulario | Un bug: el detalle está en `logs/app.log` | Reportarlo con el log |
| Los acentos o la `ñ` se ven raros en los logs de la consola de Windows | Codificación de la consola | Ejecutar con `PYTHONUTF8=1` (o `chcp 65001` en cmd) |
| Al abrir la app entra directo con otro usuario o sin pedir login | Quedó una sesión recordada ("Recordarme") | "Cerrar sesión", o borrar `~/.statspro/session.json` |
| Al abrir la app pide login aunque marqué "Recordarme" | El archivo de sesión se borró, se dañó o su usuario ya no está en la base (por ejemplo, se borró `estadisticas.db`) | Volver a iniciar sesión; el detalle queda como warning en `~/.statspro/logs/app.log` |
| `database is locked` | Otro programa (ej. un visor de SQLite) tiene la base abierta para escribir | Cerrar el otro programa y reintentar |

---

## 10. Qué todavía no se puede hacer

El estado del proyecto por historia de usuario está en el [PRD](docs/plan_desarrollo_detallado.md). Hoy, desde la aplicación:

- **La sesión recordada no vence** (v1.0): con "Recordarme", cualquiera que use tu cuenta del sistema operativo abre la app sin contraseña. La expiración llega con la US-403.
- **No se pueden cargar partidos entre dos clubes ajenos** (decidido en la US-114): van a entrar por la importación de planillas (US-201) y la carga masiva (US-207).
- **No se puede renombrar ni borrar un club propio** desde la app (los rivales sí, en "Mis clubes → Clubes rivales").

---

## 11. Sacar una versión

Todo el trabajo se junta en `develop`, y `main` tiene solo lo publicado. Una versión sale **al mergear a `main` una PR que sube el
número de versión**: [`etiquetar.yml`](.github/workflows/etiquetar.yml) crea el tag `vX.Y.Z` y lanza
[`release.yml`](.github/workflows/release.yml), que prueba, compila y publica. Si la PR no cambia el número, no se publica nada.

### Qué publica cada versión

En la pestaña _Releases_ de GitHub, tres archivos (más el código fuente, que agrega GitHub):

| Archivo | Para qué |
| --- | --- |
| `StatsPro-X.Y.Z-windows-x64-instalador.exe` | Instalador de Windows (Inno Setup): menú Inicio, acceso directo opcional, desinstalador |
| `StatsPro-X.Y.Z-windows-x64-portable.zip` | La misma app sin instalar: se descomprime y se abre `StatsPro\StatsPro.exe` |
| `statspro_X.Y.Z_amd64.deb` | Paquete de Linux (Ubuntu/Debian): se instala en `/opt/statspro` y queda el comando `statspro` |

Ninguno necesita Python. Los tres guardan los datos en `~/.statspro/` (sección 5), y desinstalar **no** los borra.

- **Windows:** el instalador no está firmado (la firma es de la US-404), así que la primera vez Windows muestra "Windows protegió su PC":
  _Más información → Ejecutar de todas formas_. Una versión nueva se instala encima de la anterior. Se desinstala desde
  _Configuración → Aplicaciones_.
- **Linux:** `sudo apt install ./statspro_X.Y.Z_amd64.deb` (con `./`, para que `apt` resuelva las dependencias). Se abre con `statspro` o
  desde el menú. Se desinstala con `sudo apt remove statspro`.

### Qué estrategia de merge va en cada PR

| PR | Cómo se mergea | Por qué |
| --- | --- | --- |
| `feature/usNNN-...` → `develop` | **Squash** | Junta los commits de trabajo en uno; el título del PR es el mensaje |
| `release/vX.Y.Z` → `develop` | **Squash** | Solo trae el cambio de versión y el changelog |
| `develop` → `main` (cierra la épica) | **Merge commit** | Con squash, las dos ramas dejan de compartir historia y la próxima PR choca con cambios que ya están |
| `hotfix/...` → `main` | **Merge commit** | `main` no acepta otro método |
| `chore/sync-vX.Y.Z` → `develop` (trae el hotfix) | **Merge commit** | Con squash, `develop` no se entera de que ya tiene esos commits |

El título del PR tiene que seguir Conventional Commits (lo controla `titulo-pr`, sección 6). _Rebase_ está desactivado. Qué número
lleva cada versión (MAJOR al cerrar un hito, MINOR al cerrar una épica, PATCH para correcciones) está en la sección 15 del PRD.

### El changelog

`CHANGELOG.md` **arranca de un borrador automático y se reescribe a mano**: cuenta, para quien usa la app, qué puede hacer de nuevo, no la lista de commits. Su sección
`## [X.Y.Z]` es la que el workflow publica como notas de la versión, así que tiene que existir antes de mergear a `main`.

- Una sección por versión, arriba la más nueva, con el título `## [X.Y.Z] - AAAA-MM-DD` (el workflow la busca así).
- Adentro, un párrafo corto de qué trae la versión y un `###` por cada área que cambió ("Cargar un partido", "El plantel"...),
  contado desde el uso: "ahora podés...", no "se agregó el caso de uso...". Al final, "Lo que todavía no hace" si cambió.
- Al final, **"Quiénes la hicieron"**: nombre y usuario de GitHub (como link, sin `@`, para no mandar notificaciones) de cada
  persona que hizo un commit o un PR en la versión. Se sacan con `git shortlog -sn vANTERIOR..HEAD` y la lista de PR mergeados;
  los bots (Dependabot, Copilot) no van. Nunca emails.
- Fuera: refactors, tests, CI y documentación, que no le cambian nada a quien usa la app. Una corrección sí va, contada como lo que
  ya no falla.
- **Borrador:** `make release VERSION=X.Y.Z` agrega la sección con los `feat`, `fix` y `refactor` desde la última versión, para no
  olvidarse de nada. No se publica tal cual. Para verlo sin tocar el archivo: `make changelog VERSION=X.Y.Z`.

### Paso a paso

Cuando ya está en `develop` la última historia de la épica:

1. **Preparar la versión**, en una rama desde `develop` actualizado:

   ```bash
   git fetch origin --tags
   git checkout -b release/vX.Y.Z origin/develop
   make release VERSION=X.Y.Z     # sin make: uv run python .github/scripts/preparar_version.py X.Y.Z
   ```

   Sube el número en `pyproject.toml`, `uv.lock` y `src/config/version.py` (la que usa la app para saber si hay una versión nueva; la
   app empaquetada no puede leer `pyproject.toml`) y agrega el borrador a `CHANGELOG.md`. Reescribir esa sección (ver arriba), y PR a
   `develop` titulada `chore(release): vX.Y.Z`, con **squash**.
2. **Probar con un pre-release**, antes de tocar `main`:
   `git fetch origin && git tag vX.Y.Z-rc.1 origin/develop && git push origin vX.Y.Z-rc.1`. En unos 30 minutos
   aparece en _Releases_ un _pre-release_ con los tres archivos y las notas de la versión. Probarlos en una máquina sin Python (por
   ejemplo Windows Sandbox): la app abre, se registra un usuario y se crea un club. En `~/.statspro/logs/app.log`, la línea del aviso
   de versión tiene que decir que **no hay versión nueva** o mostrar la que hay; un `URLError` con `CERTIFICATE_VERIFY_FAILED` quiere
   decir que el Python empaquetado no encuentra los certificados y el aviso no va a funcionar. Si algo falla, se corrige con un PR a
   `develop` y se prueba con `-rc.2`.
3. **Publicar:** PR `develop → main` titulada `chore(release): vX.Y.Z`, con **merge commit**. En el cuerpo va un `Closes #N` por cada
   historia de la épica: GitHub cierra issues solo al llegar a `main`, así que los de las PR a `develop` no las cerraron. Al
   mergearla, el tag y el release salen solos.
4. **Verificar** en _Releases_: la versión, sus notas (la sección del changelog) y los tres archivos.
5. **Limpiar los pre-release:** borrarlos en _Releases_ (ícono de basura) y borrar sus tags:
   `git push --delete origin vX.Y.Z-rc.1 && git tag -d vX.Y.Z-rc.1`.

### Hotfix: corregir una versión publicada

1. Rama `hotfix/descripcion` desde `main` (que es lo último publicado, sin la épica en curso), con la corrección y su test.
2. En la misma rama, `make release VERSION=X.Y.Z` con el PATCH siguiente, y reescribir la sección del changelog.
3. PR a `main` con **merge commit**. Al mergearla se publica sola.
4. Llevarlo a `develop`, para que la próxima versión no pierda la corrección:

   ```bash
   git fetch origin
   git checkout -b chore/sync-vX.Y.Z origin/develop
   git merge origin/main
   ```

   Si choca en `CHANGELOG.md`, van las dos secciones. PR a `develop` con **merge commit** (no _squash_).

### Armar el ejecutable en tu PC

Sirve para probar el empaquetado sin sacar una versión. Queda en `dist/StatsPro/`, y usa **tus datos reales** salvo que definas `STATSPRO_DATOS`.

```bash
cd web && npm run build && cd ..
uv run --python 3.14 --group empaquetado pyinstaller empaquetado/statspro.spec --noconfirm
```

El instalador de Windows y el `.deb` salen de esa carpeta: los comandos están al principio de `empaquetado/windows/statspro.iss` y de
`empaquetado/linux/armar_deb.sh`.

### Si el workflow falla

Si falla `etiquetar.yml`, el tag todavía no existe: se corrige con un PR (la versión embebida o el changelog) y al mergearlo se
reintenta solo. Si el tag se creó pero `release.yml` no arrancó: `gh workflow run release.yml --ref vX.Y.Z`.

`release.yml` corre en orden y **no publica nada** hasta el último job (`publicar`): si falla antes, no hay nada que deshacer.

| Falla en | Causa típica | Qué hacer |
| --- | --- | --- |
| `version` | El tag no coincide con `version` de `pyproject.toml` o con `VERSION` de `src/config/version.py` | Borrar el tag (`git push --delete origin vX.Y.Z && git tag -d vX.Y.Z`), corregir con un PR a `main`; al mergearlo se vuelve a crear |
| `tests-linux` / `tests-windows` | Un test que falla con Python 3.14 (el que va adentro del paquete) | Corregir con un PR; nuevo `-rc` |
| `build-windows` / `build-linux` | `npm run build`, PyInstaller, Inno Setup o el `.deb` | Leer el log del paso que falló; corregir con un PR; nuevo `-rc` |
| `publicar` | Falta la sección `## [X.Y.Z]` en `CHANGELOG.md` | Borrar el tag y PR a `main` con la sección; al mergearlo se vuelve a crear |

Un tag que **ya publicó** una versión no se reusa: si hay que corregirla, sale la siguiente (`vX.Y.Z+1`, ver "Hotfix" en el PRD).
