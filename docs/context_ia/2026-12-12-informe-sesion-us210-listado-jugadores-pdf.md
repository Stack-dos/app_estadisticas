# Informe de sesión — US-210: lectura del listado de jugadores en PDF (2026-12-12)

Rama: `feature/lectura-buena-fe-pdf`, sale de `feature/lectura-buena-fe-excel` (US-206) y su PR
apunta a esa rama. Nico pidió que Claude la hiciera completa.

## Por qué

La CAB publica el listado también en PDF. Con esta US, `leer_listado` acepta los dos formatos y la
pantalla de la US-213 no se entera de cuál vino.

## Decisiones

- **A. pdfplumber** (elegida por Nico, cierra el ADR-003): MIT, extrae texto y tablas por
  posición y la US-214 la reusa para la planilla de partido. Se descartaron `pypdf` (solo texto
  plano) y `PyMuPDF` (AGPL, binario pesado). Fijada en `0.11.11`.
- **B. Texto línea por línea (`extract_text`), no `extract_tables`.** En el PDF real,
  `extract_tables` devuelve todo el listado en una sola celda; el texto sale limpio, una línea por
  jugador.
- **C. El título va desde la línea `Jugadores...` hasta el encabezado**, porque en el PDF ocupa dos
  líneas.
- **D. El guion blando (U+00AD) se cambia por `" - "` en el lector del PDF**, no en
  `armar_listado`: es una rareza del PDF. Los espacios de más los limpia `armar_listado`.
- **E. Las estadísticas se quitan con una regex** (`(\s+\d+(,\d+)?){3}$`). Una línea sin
  estadísticas queda entera como nombre.
- **F. Constantes y mensajes de error compartidos** en `listado_jugadores.py`: el AC3 pide los
  mismos errores en los dos formatos.
- **G. El orden de los nombres es el de cada archivo.** El PDF y el Excel reales tienen los mismos
  20 nombres, pero 6 en otro orden (Gesdeportiva desempata distinto a los de igual cantidad de
  partidos). Se ajustó el AC2: mismo título y mismos nombres, sin importar el orden.
- **H. Fixture PDF generado, no copiado.** El PDF real usa una fuente recortada (solo trae las
  letras que usa), así que no se le pueden cambiar los nombres. `pdf_con_filas` (en el test) escribe un
  PDF mínimo con Helvetica, y declara el byte 173 como `sfthyphen` para que pdfplumber devuelva el
  mismo guion blando que el real.

## Qué cambió

- `pyproject.toml` / `uv.lock`: `pdfplumber==0.11.11` (trae `pdfminer.six`, `pypdfium2`, `pillow`
  y `cryptography`). Hay que correr `uv sync` en WSL.
- `src/infraestructura/ingest/listado_jugadores_pdf.py`: `leer_listado_pdf(ruta)`.
- `src/infraestructura/ingest/listado_jugadores.py`: `INICIO_TITULO`, `ENCABEZADO_NOMBRES`,
  `ERROR_SIN_TITULO` y `ERROR_SIN_ENCABEZADO`; el lector del Excel los importa de ahí.
- `src/infraestructura/ingest/lectores.py`: `.pdf` en `LECTORES_LISTADO`.
- `tests/unit/test_listado_jugadores_pdf.py` y `tests/integration/fixtures/listado_jugadores_anonimo.pdf`.
- Docs: PRD (US-210, decisiones previas del Hito 2, tablas de ADRs) y ADR-003 (aprobado).

## Verificación

- Suite completa (1142 passed), ruff y mypy en verde, sobre una copia del repo.
- Contra los archivos reales de `data/`: el PDF y el Excel dan el mismo título y los mismos 20
  nombres (en distinto orden), y ningún nombre del PDF arrastra números.

## Pendiente

- Solo se probó con un PDF de una página. Si un listado ocupa dos y el encabezado se repite, la
  línea del encabezado quedaría como un jugador.
- Un nombre muy largo que el PDF parta en dos líneas daría dos jugadores. No pasó en el archivo
  real.
