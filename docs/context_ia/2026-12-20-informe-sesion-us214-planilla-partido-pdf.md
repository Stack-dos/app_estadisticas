# Informe de sesión — US-214: lectura de la planilla de partido en PDF (2026-12-20)

Rama: `feature/lectura-planilla-pdf`, sale de `feature/validacion-totales` (US-215) y su PR apunta a
esa rama. Nico pidió que Claude la hiciera completa.

## Por qué

Gesdeportiva exporta la planilla en Excel y en PDF. Con esta US, `leer_planilla` acepta los dos y la
US-216 no se entera de cuál vino.

## Decisiones

- **A. Texto línea por línea (`extract_text`), no `extract_tables`.** Las tablas salen bien en el PDF
  real, pero el título y el club están fuera de ellas: habría que leer el texto igual y unir las dos
  cosas.
- **B. Cada línea se corta desde la derecha.** Los valores son siempre 20 y el nombre tiene una
  cantidad variable de palabras. Si falta un valor, una palabra del nombre cae en `MIN` y se rechaza.
- **C. La fila de grupos no se exige.** El PDF real solo la trae en el primer equipo. Los encabezados
  sí se exigen completos y en orden.
- **D. El club es la última línea antes de los encabezados**, sin contar la del entrenador ni la de
  grupos. En el primer equipo, lo anterior es el título, que ocupa dos líneas.
- **E. En el título solo separa datos el guion blando seguido de un espacio.** Un club con guion en el
  nombre no lo corta.
- **F. `armar_equipo` y `pdf.py` se comparten.** Salieron del lector de Excel (US-201) y del listado en
  PDF (US-210), sin cambiar su comportamiento.
- **G. Fixture generado con `pdf_con_filas`** a partir del fixture de Excel, con entrenadores,
  titulares y capitanes inventados. La función pasó a `tests/unit/ayudantes_pdf.py`.

## Qué cambió

- `src/infraestructura/ingest/planilla_partido_pdf.py`: `leer_planilla_pdf(ruta)`.
- `src/infraestructura/ingest/pdf.py`: `lineas_de_pdf` y `GUION_BLANDO`.
- `src/infraestructura/ingest/planilla_partido.py`: `armar_equipo`.
- `src/infraestructura/ingest/lectores.py`: `.pdf` en `LECTORES_PLANILLA`.
- `tests/unit/test_planilla_partido_pdf.py`, `tests/unit/ayudantes_pdf.py` y
  `tests/integration/fixtures/planilla_partido_anonima.pdf`.
- Docs: PRD (US-214) y ADR-003.

## Verificación

- Suite habitual (1278 passed, 38 deselected), ruff y mypy en verde.
- El PDF y el Excel reales de `data/` dan el mismo `PlanillaPartidoDTO`, y `validar_totales` no
  encuentra diferencias.

## Pendiente

- Solo se probó con un PDF real, de una página. Si un nombre largo se parte en dos líneas, o si un
  equipo sigue en otra página con los encabezados repetidos, la planilla se rechaza con un error.
- Una celda vacía se rechaza siempre. En el Excel se acepta si es de una columna que se ignora (`%`,
  `VAL`, `+/-`).
