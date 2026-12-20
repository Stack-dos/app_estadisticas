# ADR-003: Protocolo de Ingesta de archivos de Gesdeportiva (Excel y PDF)

- **Estado**: Aprobado (Excel en la US-206, PDF en la US-210)
- **Fecha**: 2026-10-03 · **Actualizado**: 2026-12-12 (US-206: openpyxl directo para el Excel; US-210: pdfplumber para el PDF)

## Contexto

Las US-201 y US-206 (Hito 2) convierten archivos que exporta Gesdeportiva, el sistema de la CAB
(Confederación Argentina de Básquetbol), en datos persistibles sin transcripción manual. Hasta el
2026-10-31 este ADR era un borrador, porque no había ningún archivo real para fijar el mapeo.

El 2026-10-31 se revisaron archivos reales de un partido U13 del Asociativo 2026. En el repositorio
están en `data/`, pero tienen nombres reales de menores de edad, así que no se suben: los tests
usan copias anonimizadas.

Hay **dos tipos de archivo**, y cada uno viene en **dos formatos** (Excel y PDF) con el mismo
contenido:

| Archivo               | Para qué sirve                                   | Historia |
| --------------------- | ------------------------------------------------ | -------- |
| Planilla de partido   | Boxscore de los dos equipos de un partido        | US-201   |
| Listado de jugadores  | Lista de buena fe de un club en una competencia  | US-206   |

### Respuestas a las preguntas que dejaba abiertas el borrador

1. **¿El formato es siempre el mismo?** Con un solo partido y un solo listado no se puede
   confirmar que no cambie entre categorías o competencias. Lo que sí se ve es que el archivo
   tiene marcadores de texto fijos (`Nombre`, `TOTALES`, `Apellidos y Nombre`). Conviene buscar
   esos marcadores en vez de confiar en posiciones.
2. **¿Una hoja o varias?** Una sola hoja por archivo: `Estadísticas-` en la planilla de partido y
   `Jugadores-Equipo` en el listado.
3. **Casos borde encontrados:**
   - El título va en celdas combinadas y concentra los datos del contexto, separados por un guion entre espacios.
     En la planilla: `Estadísticas - LOCAL vs VISITANTE - CATEGORÍA - CIUDAD - COMPETENCIA -
     TEMPORADA - ORGANIZADOR - AÑO`. En el listado: `Jugadores - CLUB - CATEGORÍA - CIUDAD -
     COMPETENCIA - TEMPORADA - ORGANIZADOR - AÑO`.
   - Los encabezados no están en la primera fila, y en la planilla los dos equipos no están en
     filas fijas (el segundo bloque arranca en la fila 31, con una fila vacía antes del primer
     jugador).
   - **Todas las celdas son texto**, incluso los números. Los minutos vienen como `mm:ss`, los
     tiros como `convertidos/lanzados` en una celda (`1/8`), y los promedios del listado con coma
     decimal (`21,2`).
   - Hay nombres con espacios al final (`NAVARRO, AGUSTÍN `).
   - Los dos archivos nombran distinto la misma categoría (`U13MX` en la planilla, `INFANTILES
     MIXTO` en el listado) y al organizador (`CABB` y `FEDERACION DE BASQUETBOL DE LA PROVINCIA
     DE CORDOBA`).
   - **Ninguno trae DNI, año de nacimiento, fecha del partido ni estadio.**
   - El PDF de la planilla marca titulares (`*`), capitán (`(CAP)`) y entrenador; el Excel no.

## Alternativas Consideradas

### Cómo mapear las columnas

- **Mapeo fijo en código, buscando los encabezados por texto:** el parser busca la fila que tiene
  `Nombre` (o `Apellidos y Nombre`) y toma cada columna por su título, no por su posición. Es
  simple y aguanta que los bloques se corran de fila.
- **Mapeo configurable (archivo externo):** el mapeo vive en un `.yaml` aparte. Sirve si hay varias
  fuentes o formatos que cambian seguido; acá hay una sola fuente (Gesdeportiva).
- **Detección por similitud de nombre (fuzzy matching):** más tolerante, pero menos predecible y
  más difícil de testear. Con títulos de columna fijos no hace falta.

### Cómo leer el PDF

- **`pdfplumber`:** extrae tablas con la posición de cada celda; Python puro, licencia MIT.
- **`pypdf`:** extrae texto, pero no la estructura de tabla: habría que separar las columnas a mano.
- **`camelot`:** bueno para tablas, pero necesita Ghostscript u OpenCV instalados, lo que complica
  el empaquetado (US-404).

## Decisión Tomada

- Mapeo fijo en código, buscando los encabezados por texto.
- **En la planilla de partido se exige la secuencia exacta de encabezados (decidido en la US-201,
  2026-12-19)**, en vez de tomar cada columna por su título: `A/I` se repite tres veces y `TC` tiene
  dos significados. El bloque puede estar en cualquier fila o columna, pero si Gesdeportiva agrega,
  saca o mueve una columna, la planilla se rechaza con un error claro.
- **`pdfplumber` para el PDF (decidido en la US-210, 2026-12-12)**, fijado en `pdfplumber==0.11.11`.
  La US-214 lo reusa para la planilla de partido, que es una tabla. Se descartó `pypdf` (solo texto
  plano) y `PyMuPDF` (licencia AGPL y binario pesado). Para el listado alcanza con
  `extract_text()` línea por línea: el texto sale igual que en pantalla, con dos rarezas que
  resuelve el lector del PDF y no `armar_listado`:
  - Los guiones del título vienen como **guion blando** (U+00AD) y a veces sin el espacio de antes
    (`MIXTO­ CORDOBA`). El lector los cambia por `" - "` y `armar_listado` limpia los espacios.
  - El título ocupa **dos líneas** (corta antes del organizador): va desde la línea que empieza con
    `Jugadores` hasta el encabezado.
  - Cada jugador es una línea con las tres estadísticas al final (`25 21,2 3,6`), que se quitan
    con una regex.
- **La planilla de partido en PDF también se lee con `extract_text()` (decidido en la US-214,
  2026-12-20)**, no con `extract_tables()`: el título y el club están fuera de las tablas, así que el
  texto hace falta igual. Cada línea se corta desde la derecha en sus 20 valores; si falta uno, una
  palabra del nombre cae en `MIN` y la planilla se rechaza.
- El PDF y el Excel del mismo listado dan el mismo título y los mismos nombres, pero **no
  siempre en el mismo orden**: en los archivos reales, Gesdeportiva desempata distinto a los
  jugadores con los mismos partidos. Cada lector conserva el orden de su archivo.
- **`openpyxl` directo para el Excel (decidido en la US-206, 2026-12-12)**, sin pandas. La propuesta
  original era `pandas` + `openpyxl`, pero `pandas.read_excel` supone una tabla con el encabezado en
  la primera fila. Acá hay un título combinado, un encabezado corrido y filas vacías con formato
  (la hoja dice `A1:G100` y los datos terminan en la fila 30), así que pandas obligaba a leer con
  `header=None` y a pelear con los `NaN`. Con `iter_rows(values_only=True)` se recorre la hoja
  como tuplas y se busca cada marcador por texto. pandas igual necesita openpyxl para leer
  `.xlsx`, así que no se agrega nada que no hiciera falta.
- Lo común a los dos formatos (validar el título y limpiar los nombres) vive en una función
  compartida (`armar_listado` para el listado), y cada lector solo sabe dónde está cada dato en
  su archivo.
- Cada parser devuelve el mismo DTO para los dos formatos (`PlanillaPartidoDTO` o
  `ListadoJugadoresDTO`), así el resto de la ingesta no sabe de qué formato vino el archivo.
- Competencia, categoría y fecha no se toman del archivo: los nombres no coinciden entre archivos
  y la fecha no viene. Se eligen en la pantalla, con una sugerencia cuando el nombre coincide.

## Ventajas y Desventajas

- **Ventajas:**
  - No se agrega configuración que hoy no hace falta.
  - Los encabezados buscados por texto aguantan filas corridas.
  - El DTO común permite probar la ingesta sin archivos.
- **Desventajas:**
  - Si Gesdeportiva cambia los títulos de las columnas, hay que tocar código. Se mitiga con
    `FormatoArchivoInvalidoError`, que dice qué encabezado faltó.
  - `pdfplumber` suma una dependencia (más `pdfminer.six`).
  - Leer el PDF es más frágil que leer el Excel: si el PDF da problemas, se puede dejar solo el
    Excel sin tocar el resto.
