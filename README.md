<div align="center">

<img src="web/public/logo/statspro-isotipo.svg" alt="Logo de StatsPro" width="110">

# StatsPro Basketball

**Las estadísticas de tu equipo de básquet, en tu computadora y sin internet.**

Cargá un partido o importá la planilla, y mirá cómo viene el equipo y cada jugador.

[![Descargas](https://img.shields.io/github/downloads/Stack-dos/app_estadisticas/total?style=for-the-badge&label=descargas&color=F26A2E)](https://github.com/Stack-dos/app_estadisticas/releases)
[![Última versión](https://img.shields.io/github/v/release/Stack-dos/app_estadisticas?style=for-the-badge&label=versi%C3%B3n&color=14213D)](https://github.com/Stack-dos/app_estadisticas/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/Stack-dos/app_estadisticas/MainAction.yml?branch=develop&style=for-the-badge&label=CI)](https://github.com/Stack-dos/app_estadisticas/actions/workflows/MainAction.yml)

[**Descargar**](#descargar) · [Qué podés hacer](#qué-podés-hacer) · [Levantar el proyecto](#levantar-el-proyecto) · [Tecnologías](#tecnologías) · [Documentación](#documentación)

<img src="docs/img/demo.gif" alt="Recorrido por StatsPro: el inicio con el último partido y los promedios, el boxscore de un partido y la ficha de un jugador" width="100%">

<sub>Los clubes y jugadores de la demo son ficticios.</sub>

</div>

## Qué es

StatsPro es una aplicación de escritorio para entrenadores de básquet, pensada para los clubes de Córdoba, Argentina. Reemplaza las planillas sueltas: guarda los partidos de cada torneo y arma sola los promedios, los líderes y la evolución de cada jugador.

Funciona sin conexión y los datos quedan en tu computadora, no en un servidor.

## Qué podés hacer

| | |
| --- | --- |
| 🏀 **Ver cómo viene el equipo** | Último partido, racha, puntos a favor y en contra, líderes y gráficos de tiro. |
| 📥 **Importar planillas** | Subís los Excel o PDF de los partidos, de a uno o varios juntos, y la app avisa si alguno ya estaba cargado. |
| ✍️ **Cargar un partido a mano** | Un asistente de tres pasos con una planilla tipo Excel, el marcador en vivo y control de errores. |
| 👤 **Seguir a cada jugador** | Promedios, puesto en el equipo, mejores marcas, porcentajes de tiro e historial por temporada. |
| 🏆 **Organizar los torneos** | Competencias, categorías, inscripciones y listas de buena fe, que también se importan. |
| 🔗 **Unir jugadores repetidos** | La app sugiere posibles duplicados y suma sus partidos en una sola ficha. |

**Lo próximo:** estadísticas avanzadas, como eficiencia y posesiones, y comparativas. El plan completo está en el [PRD](docs/plan_desarrollo_detallado.md) y las novedades de cada versión, en el [CHANGELOG](CHANGELOG.md).

## Descargar

Para usar la app no hace falta instalar Python ni Node. Bajá el archivo de tu sistema desde la **[última versión](https://github.com/Stack-dos/app_estadisticas/releases/latest)**:

| Sistema | Archivo | Cómo se abre |
| --- | --- | --- |
| **Windows** | `StatsPro-X.Y.Z-windows-x64-instalador.exe` | Ejecutalo y seguí los pasos. |
| **Windows, sin instalar** | `StatsPro-X.Y.Z-windows-x64-portable.zip` | Descomprimilo y abrí `StatsPro\StatsPro.exe`. |
| **Linux** (Ubuntu 24.04, Debian 13 o más nuevos) | `statspro_X.Y.Z_amd64.deb` | `sudo apt install ./statspro_X.Y.Z_amd64.deb` y después `statspro`. |

> [!NOTE]
> El instalador de Windows todavía no está firmado. Si aparece "Windows protegió su PC", tocá _Más información → Ejecutar de todas formas_.

Para actualizar, instalá la versión nueva encima: tus datos se conservan. Están en `~/.statspro/`, dentro de la carpeta de tu usuario.

## Levantar el proyecto

Esta parte es para quien quiera ver el código o modificarlo.

**1. Instalá los requisitos:** [Git](https://git-scm.com/), [uv](https://docs.astral.sh/uv/) (se ocupa de Python y sus dependencias) y [Node](https://nodejs.org/) 24.15 o más nuevo. En Linux, la ventana necesita además [paquetes del sistema](RUNBOOK.md#2-cómo-abrir-la-aplicación).

**2. Cloná el repositorio e instalá las dependencias:**

```bash
git clone https://github.com/Stack-dos/app_estadisticas.git
cd app_estadisticas
uv sync
cd web
npm ci
npm run build
cd ..
```

**3. Abrí la aplicación:**

```bash
uv run python src/main.py
```

La base de datos se crea sola la primera vez.

> [!WARNING]
> Si ya usás StatsPro en esa computadora, este comando abre **tus datos reales**. Para probar sin tocarlos, usá `make app_copia`, que trabaja sobre una copia.

### Comandos útiles

Necesitan `make`. Si no lo tenés, los comandos que corre cada uno están en el [Makefile](Makefile).

| Comando | Qué hace |
| --- | --- |
| `make app` | Compila la interfaz y abre la app con tus datos reales |
| `make app_copia` | Lo mismo, sobre una copia de tus datos |
| `make web` | API e interfaz en el navegador, con recarga al guardar (datos reales) |
| `make api` | Solo la API, con su documentación interactiva en `/docs` (datos reales) |
| `make run_test` | Tests de Python con cobertura |
| `make web_check` | Lint, tipos, tests y compilación de la interfaz |
| `make web_e2e` | Tests de punta a punta en un navegador, con una base temporal |

La base de datos, los logs, Docker y los problemas frecuentes están en el **[RUNBOOK](RUNBOOK.md)**.

## Tecnologías

| | | |
| --- | --- | --- |
| **Interfaz** | <img src="https://skillicons.dev/icons?i=nextjs,react,ts,tailwind" alt="Next.js, React, TypeScript, Tailwind CSS" height="40"> | Next.js 16, React 19, TypeScript, Tailwind CSS 4, shadcn/ui y SWR |
| **API y datos** | <img src="https://skillicons.dev/icons?i=py,fastapi,sqlite" alt="Python, FastAPI, SQLite" height="40"> | Python 3.12+, FastAPI, Uvicorn, SQLite y yoyo-migrations |
| **Calidad y CI** | <img src="https://skillicons.dev/icons?i=vitest,docker,githubactions" alt="Vitest, Docker, GitHub Actions" height="40"> | pytest, Vitest, Playwright, Ruff, mypy, ESLint, pip-audit, Docker y GitHub Actions |

Además, **pywebview** muestra la interfaz en una ventana propia, **openpyxl** y **pdfplumber** leen las planillas, **PyInstaller** arma el ejecutable y **uv** maneja Python y sus dependencias.

## Cómo funciona por dentro

Todo corre en la misma computadora. La ventana muestra la interfaz, que le pide los datos a una API local; la API usa la lógica de negocio y guarda en SQLite.

```mermaid
flowchart LR
    V["Ventana<br/>pywebview"] --> W["Interfaz<br/>Next.js"]
    W -->|HTTP local| A["API<br/>FastAPI"]
    A --> C["Casos de uso<br/>y dominio"]
    C --> D[("SQLite")]
    P["Planillas<br/>Excel y PDF"] --> W
```

El código sigue una **arquitectura hexagonal**: las reglas del negocio no dependen de la base de datos ni de la interfaz. Por eso se pudo cambiar toda la interfaz en la versión 1.2.0 sin perder los datos ya cargados.

```text
src/
├── main.py             Punto de entrada: abre la ventana
├── dominio/            Entidades, contratos de repositorios y excepciones de negocio
├── aplicacion/         Casos de uso, DTOs y la sesión en memoria
└── infraestructura/    SQLite, seguridad, logs, la API local y la ventana
web/                    La interfaz en Next.js
tests/                  Tests unitarios y de integración
empaquetado/            Lo que arma los instaladores de Windows y Linux
docs/                   Documentación técnica, plan de desarrollo e informes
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

---

<div align="center">

Hecho en Córdoba, Argentina, por [Stack-dos](https://github.com/Stack-dos).

</div>
