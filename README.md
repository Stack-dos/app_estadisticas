# StatsPro Basketball — estadísticas de básquet

Aplicación **local (offline-first)** para que entrenadores de básquet carguen las estadísticas de sus partidos y obtengan estadísticas avanzadas de jugadores y equipos.
Está pensada para el básquet de Córdoba: clubes, competencias, categorías, listas de buena fe y boxscores.

## Estado actual

La aplicación es de **escritorio**: se abre en su propia ventana. Permite manejar clubes, jugadores, competencias, categorías y listas de buena fe, cargar partidos a mano e importar planillas en Excel o PDF. Las estadísticas avanzadas son lo próximo. El plan completo está en el [PRD](docs/plan_desarrollo_detallado.md).

## Descargar

Cada versión publicada está en [Releases](https://github.com/nicopinera/app_estadisticas/releases): instalador `.exe` y `.zip`
portable para Windows, y `.deb` para Linux. No hace falta Python. Cómo instalarlos: sección 11 del [RUNBOOK](RUNBOOK.md).

## Inicio rápido

Necesitás [uv](https://docs.astral.sh/uv/) (instala Python y las dependencias; no hace falta `pip`) y [Node](https://nodejs.org/) 24.15 o más nuevo.

```bash
git clone https://github.com/nicopinera/app_estadisticas.git
cd app_estadisticas
uv sync                          # instala lo de Python
cd web && npm ci && npm run build && cd ..   # instala y compila la interfaz
uv run python src/main.py        # abre la aplicación (crea la base de datos sola)
uv run pytest                    # corre los tests
```

`make app` compila la interfaz y abre la aplicación con tus datos reales; para probar sin tocarlos, `make app_copia` la abre sobre una copia. En Linux, la ventana necesita paquetes del sistema (RUNBOOK, sección 2). Cómo operar el proyecto (base de datos, logs, tests, Docker, dependencias) está en el **[RUNBOOK](RUNBOOK.md)**.

## Tecnologías

- **Python ≥ 3.12**, con dependencias y entorno manejados por **uv** (`pyproject.toml` + `uv.lock`, versiones fijas).
- **Next.js** para la interfaz (`web/`), sobre una API local en **FastAPI**. Se ven en una ventana de **pywebview**; **PyInstaller** arma el ejecutable.
- **SQLite** para la persistencia local.
- Calidad: **pytest** (+ cobertura), **ruff** (estilo), **mypy** (tipos), **pip-audit** (seguridad de dependencias), **Docker** y **GitHub Actions** (CI).

## Cómo está organizado el código

Sigue una **Arquitectura Limpia / Hexagonal**: la lógica de negocio no depende de la base de datos ni de la interfaz.

```text
src/
├── main.py             Punto de entrada: abre la ventana
├── utils.py            Helpers puros compartidos
├── dominio/            Entidades, contratos de repositorios y excepciones de negocio
├── aplicacion/         Casos de uso, DTOs y la sesión en memoria
└── infraestructura/    SQLite, logger, seguridad, la API local (api) y la ventana (escritorio.py)
web/                    La interfaz: Next.js sobre la API local
tests/
├── unit/               Tests sin base de datos (rápidos)
└── integration/        Tests con SQLite real y los casos de uso de punta a punta
docs/                   Documentación técnica, plan de desarrollo (PRD) e informes de trabajo
```

## Documentación

| Qué buscás                                            | Dónde                                                                      |
| ----------------------------------------------------- | -------------------------------------------------------------------------- |
| Cómo operar el proyecto (base, logs, tests, Docker)   | [RUNBOOK.md](RUNBOOK.md)                                                   |
| Plan de desarrollo, historias de usuario y decisiones | [docs/plan_desarrollo_detallado.md](docs/plan_desarrollo_detallado.md)     |
| Qué hace cada caso de uso, paso a paso                | [docs/info_modulo/03-casos-de-uso.md](docs/info_modulo/03-casos-de-uso.md) |
| Arquitectura, patrones, testing, Docker               | [docs/info_modulo/](docs/info_modulo/) (guías numeradas)                   |
| La interfaz: Next.js, componentes y pantallas         | [16-front-nextjs.md](docs/info_modulo/16-front-nextjs.md)                  |
| La API local: HTTP, FastAPI, token y errores          | [15-api-local-fastapi.md](docs/info_modulo/15-api-local-fastapi.md)        |
| Estadísticas avanzadas: fórmulas y ejemplos           | [17-estadisticas-avanzadas.md](docs/info_modulo/17-estadisticas-avanzadas.md) |
| Informes de trabajo y decisiones tomadas              | [docs/context_ia/](docs/context_ia/)                                       |
| Ideas de mejora y revisión del CI                     | [docs/ideas-aprendizaje.md](docs/ideas-aprendizaje.md)                     |

## Contribuir

- Los commits siguen el formato `TIPO: descripción corta` (ver [docs/info_modulo/02-reglas.md](docs/info_modulo/02-reglas.md)). El **título
  del PR** también: al mergear con _squash_ es el commit que queda, y de ahí sale el [CHANGELOG](CHANGELOG.md).
- Antes de abrir un Pull Request: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` y `uv run mypy src/ --strict --explicit-package-bases` deben pasar. El CI los corre por vos en cada PR.
