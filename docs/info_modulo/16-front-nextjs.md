# El front en Next.js

> Cómo está armada la interfaz nueva de StatsPro y los conceptos para entenderla. Código: `web/`. Historias: US-237 a US-241.
> Decisión: [ADR-014](../adr/ADR-014-interfaz-web-y-escritorio.md). La API con la que habla:
> [guía 15](15-api-local-fastapi.md).

## 1. Las piezas

| Pieza | Qué es | Para qué está |
|---|---|---|
| **TypeScript** | JavaScript con tipos | Es para el front lo que `mypy` para Python: avisa antes de ejecutar |
| **React** | una librería para armar pantallas con funciones | Cada función es un **componente**: recibe datos y devuelve lo que se ve |
| **Next.js** | un armazón sobre React | Pone las rutas, el build y el servidor de desarrollo |
| **Tailwind** | estilos escritos como clases cortas | `p-4` es "margen interno de 16 px". No hay archivos CSS por pantalla |
| **shadcn/ui** | componentes ya hechos (botón, menú, tabla) | No es una dependencia: copia el código a `components/ui/` y se edita como propio |

**Una ruta es una carpeta.** `app/(interna)/clubes/page.tsx` es la pantalla `/clubes`. Un `layout.tsx` envuelve a todas las que
están en su carpeta: ahí va lo que se repite, como el menú.

**Comparación con Flet** (la interfaz anterior, retirada en la US-242):

| Flet | Next.js |
|---|---|
| `estilo.py` | `app/globals.css` |
| `components/` | `components/` |
| la tabla de rutas de `app.py` | las carpetas de `app/` |
| `page.update()` | no hace falta: React redibuja solo cuando cambia un estado |

## 2. Exportación estática

`npm run build` deja en `out/` archivos HTML, CSS y JS sueltos (`output: "export"`). En la PC del usuario no hay Node: la
ventana los pide a la API local, que los sirve desde la misma dirección (`infraestructura/api/front.py`), y todos los
datos salen de `/api`.

Por eso **no se puede usar nada que necesite un servidor de Next**: *Server Actions*, cookies, *rewrites* o rutas con un
id que no se conoce al compilar (`/partidos/[id]`). Para el detalle de algo, el id va como parámetro: `/partidos/ver?id=5`.

**Componentes de servidor y de cliente.** Un componente corre al compilar, salvo que su archivo empiece con
`"use client"`. Lo necesita el que usa estado, eventos o el navegador (`onClick`, `useState`, `localStorage`).

## 3. El tema

`app/globals.css` es el único lugar con colores. Cada uno es un **rol**, no un color: `bg-primary`, `text-destructive`.
Cambiar de modo es cambiar el valor de los roles, y ninguna pantalla se entera.

- El diseño es **"Estadio"** (US-238): verde muy oscuro, letra Archivo y tarjetas redondeadas. Reemplaza a la paleta
  "Pizarra" de la US-111, la de la versión de Flet.
- **El naranja (`marca`) es siempre el club propio y el lila (`rival`), el otro equipo.** No son para botones ni para
  estados. La acción principal de una pantalla usa `primary`.
- **Oscuro por defecto:** el HTML ya sale con la clase `dark`. `SCRIPT_TEMA` la saca, antes de dibujar, si se eligió el
  claro. Hacerlo desde React llegaría tarde y se vería un destello.
- **`cifra`** es la clase de los títulos y los números grandes: la misma Archivo, angosta y pesada, como en un tablero.
- **`<Estadio>`** pone el estadio desenfocado de fondo. Es para pantallas de entrada y encabezados, no para trabajar
  encima. Queda oscuro también en modo claro: lleva la clase `dark`, y los roles valen para lo que tiene adentro.
  - **`trasLaBarra`** lo extiende por detrás de la barra de arriba. La usan Inicio, el partido y la ficha del jugador.
  - La barra marca con `data-arriba` si la página está arriba de todo. Con las dos cosas, `globals.css` la deja
    transparente (`:has()`), y al bajar se vuelve sólida.
- **Las animaciones** son de CSS. Si el sistema tiene "reducir movimiento", se apagan todas.
  - **`cascada`** hace entrar de a uno los bloques de una pantalla. La pone `<Pagina>` en el contenedor, y cada bloque se
    anima cuando aparece. Así se ve el contenido que llega de la API y no la espera.
  - **`<NumeroTablero>`** hace girar los dígitos del marcador. Cada uno es una tira del 0 al 9 que se desliza.
  - **`animate-barra`** hace crecer las barras acostadas de los gráficos, y **`animate-columna`**, las paradas.
  - **`<Pagina quieta>`** no anima nada. La usan la carga de un partido y la importación: al escribir, molesta.
- `web/tests/tema.test.ts` lee el CSS y verifica el contraste AA de cada par de fondo y texto en los dos modos.

**Límite conocido:** el modo elegido se guarda en `localStorage`, que es por dirección, y la dirección incluye el puerto.
En el escritorio el puerto cambia en cada arranque, así que ahí se recuerda solo hasta cerrar la app. Guardarlo de forma
permanente es de la US-401.

## 4. Cómo habla con la API

```text
componente ─▶ useSesion() ─▶ pedir(api.GET("/api/sesion")) ─▶ HTTP ─▶ FastAPI
              guarda en        agrega el token, revisa la
              memoria (SWR)    respuesta y lanza ErrorApi
```

**Los tipos salen de la API.** `make tipos_api` exporta el contrato de FastAPI (`web/openapi.json`) y genera
`lib/api/esquema.ts`. Si alguien renombra un campo de un DTO, el front deja de compilar en vez de fallar en la pantalla.
Los dos archivos van en el repo y nunca se editan a mano; un test de Python y `npm run tipos` fallan si quedaron viejos.

**El token** llega en la dirección que abre la ventana: `http://127.0.0.1:<puerto>/#t=<token>`. El front lo pasa a
`sessionStorage` y lo saca de la barra. Era lo que la spike había dejado sin decidir:

| Opción | Por qué sí o por qué no |
|---|---|
| **`#t=`** (elegida) | El navegador nunca manda al servidor lo que va después del `#`: no puede quedar en un log. Funciona igual en la ventana y en un navegador |
| `?t=` (la del spike) | Viaja al servidor con el primer pedido |
| `js_api` de pywebview | Solo existe dentro de la ventana: no serviría para desarrollar |
| Cookie | Se manda sola en cada pedido, también en los que arme otra página, y habría que protegerla aparte |

**La URL base** es la de la propia ventana: la misma dirección sirve el front y la API.

**Los errores** son siempre un `ErrorApi`, con el `codigo` para decidir y el mensaje para mostrar. `<AvisoError>` lo
muestra con el código para buscarlo en el log. Si la API no contesta, el mensaje dice qué hacer.

**SWR** guarda en memoria lo que ya se pidió: si el menú y la barra usan la sesión, se pide una sola vez. Al cambiar de
club se vuelve a pedir todo lo demás.

### Agregar un pedido

```tsx
const { data: clubes, error } = useSWR<Club[], ErrorApi>("/api/clubes", () => pedir(api.GET("/api/clubes")));

await pedir(api.POST("/api/clubes", { body: { nombre } }));   // para guardar, desde un botón
```

## 5. Desarrollar: `make web`

Levanta la API y `next dev` juntos e imprime la dirección con el token. Los cambios se ven al guardar.

```text
navegador ── localhost:3000 ──▶ next dev ── /api/* ──▶ API local (puerto al azar)
```

`next dev` le reenvía a la API lo que empieza con `/api`. Sin eso serían dos direcciones distintas y el navegador
bloquearía los pedidos (**CORS**). Los dos atienden solo a esta PC. **Usa la base real** de `~/.statspro/`.

## 6. Los componentes compartidos

| Componente | Qué hace | Equivalente en Flet |
|---|---|---|
| `MarcoInterno` | menú, barra y contenido; sin sesión no muestra la pantalla | `crear_vista_interna` |
| `BarraSuperior` | el menú, el club activo (un desplegable para cambiarlo o agregar otro), la guía, el modo y "Cerrar sesión". Queda fija arriba, y transparente sobre un estadio | `barra_superior.py` |
| `Menu` | las secciones en pastillas, una por fila de `lib/destinos.ts` | `menu_lateral.py` |
| `EscudoClub` | las iniciales del club: naranja el propio, lila el rival | el círculo de `clubes_screen.py` |
| `NombreClub` | el escudo y el nombre de un equipo; el propio, en naranja | — |
| `ListaPartidos` | los partidos como renglones de un tablero, por mes; el renglón entero es un link | `partidos_screen.py` |
| `Pagina` | título, subtítulo, botones de la pantalla y márgenes | `crear_pagina` |
| `PaginaConPortada` | lo mismo, con un estadio de lado a lado en lugar del título | — |
| `Marcador` | el partido en el estadio: resultado, cuartos y acciones. Está en Inicio y en el partido | — |
| `MejoresDelPartido` | quién hizo más puntos, rebotes y asistencias, y la mejor valoración | — |
| `ResumenClub` y `PartidosAnteriores` | la racha, los promedios del club y sus últimos resultados | — |
| `PortadaJugador` | el jugador en el estadio: número, promedios, puesto y compañeros | — |
| `TablaDatos` | números a la derecha y la fila que responde al mouse | `tabla_datos.py` |
| `Tarjeta` | un bloque con su título | `_tarjeta` |
| `Dialogo` | una ventana chica sobre la pantalla | `ft.AlertDialog` |
| `Confirmacion` | pregunta antes de borrar; si falla queda abierta con el motivo | `pedir_confirmacion` |
| `Opciones` | dos o tres opciones a la vista, para elegir una | `ft.SegmentedButton` |
| `Selector` | una lista desplegable, la del sistema | `ft.Dropdown` |
| `Casilla` | una casilla con su texto | `ft.Checkbox` |
| `PestanasTorneos` | las cuatro pantallas de Torneos, cada una con su dirección | `subnav_torneos.py` |
| `useFiltros` | los filtros por año y categoría, y lo que queda visible | `filtrar_competencias` y `filtrar_inscripciones` |
| `AvisoError` | un error de la API y "Reintentar" | `crear_etiqueta_error` |

Con `make web` abierto, `/muestrario` los muestra juntos. No existe en la app compilada.

**Agregar una pantalla:** crear `app/(interna)/<ruta>/page.tsx` con `<Pagina>` (o `<PaginaConPortada>`) adentro. El menú y la barra ya vienen del
`layout.tsx` de esa carpeta; los paréntesis de `(interna)` agrupan sin aparecer en la dirección. Si va en el menú, se
agrega su fila en `lib/destinos.ts`. Con `conClub: true`, esa sección lleva a "Mis clubes" si no hay un club activo.

**Una tabla:**

```tsx
<TablaDatos
  nombre="Jugadores"
  columnas={[
    { titulo: "Jugador", celda: (j) => j.apellido },
    { titulo: "PTS", celda: (j) => j.puntos, numerica: true },
  ]}
  filas={jugadores}
  clave={(j) => j.idJugador}
  vacio={{ mensaje: "Todavía no hay jugadores.", accion: <Button>Agregar jugador</Button> }}
/>
```

`vacio` es obligatorio: una tabla sin filas siempre dice qué hacer. Si falló la carga va `AvisoError`, no la tabla vacía,
que daría a entender que no hay datos.

## 7. Formularios y sesión

```tsx
<Formulario boton="Crear club" siFalla="No se pudo crear el club" alEnviar={({ nombre = "" }) => crear(nombre)}>
  <Campo etiqueta="Nombre del club" name="nombre" />
</Formulario>
```

- **El navegador guarda lo que se escribe**, no React: `Formulario` lo lee al enviar, por el `name` de cada campo. Es un
  formulario **no controlado**, y evita un estado por campo.
- **No valida nada.** Las reglas están en el dominio, en Python, y su mensaje llega con el error. Repetirlas acá sería
  tener dos versiones de la misma regla.
- **`useAccion`** es la base: sirve para cualquier botón que llame a la API. Evita el doble clic y deja el error listo
  para `AvisoError`. Solo muestra el código del error si la falla es nuestra (500 o más).

**Si una acción son dos escrituras, va un solo pedido.** Crear un jugador y sumarlo al club es
`POST /api/clubes/{id}/jugadores`, y Python guarda las dos cosas en una transacción. Con dos pedidos, si falla el segundo
queda un jugador suelto.

Lo mismo al cambiar las categorías de una competencia: `PUT /api/competencias/{id}/categorias` recibe todas las que tienen
que quedar. La excepción es inscribir al club con todo el plantel: son dos pedidos, porque ya se acepta que algún jugador
no entre. Si falla el segundo, la pantalla dice que el club quedó inscripto y dónde sumar los jugadores.

**Controlado o no controlado.** Un campo es **controlado** si su valor vive en un `useState`. Hace falta cuando otra parte
de la pantalla depende de él: en Inscripciones, las categorías que se ofrecen dependen de la competencia elegida.

**La `key` también sirve para empezar de cero.** Si cambia, React descarta el componente y arma otro, sin su estado. La
vista previa de una importación la usa para olvidar lo elegido al cambiar de club.

**El asistente de carga guarda solo lo que se decidió** (`components/partidos/carga.ts`). El `Borrador` vive arriba de los
tres pasos, y por eso "Atrás" no pierde nada. Lo que se puede calcular no se guarda: los puntos, el marcador, la fila
"Equipo" y las filas de la planilla se rehacen en cada dibujo. Se llama **estado derivado**, y así nunca quedan dos datos
que se contradicen.

**La planilla es la excepción a "no valida nada".** La API rechaza un T2C mayor que el T2L, pero no dice en qué fila. Las
reglas que se pueden señalar en una celda están también en `components/planilla-boxscore/modelo.ts`. Python las vuelve a revisar al
guardar: si cambia una regla en `dominio/entidades/partido.py`, hay que cambiarla en los dos lados.

**El teclado de la planilla** se escucha una sola vez, en la `<table>` (`moverConTeclado`): lo que pasa en una celda "sube"
a los elementos que la contienen. Enter y las flechas buscan la celda de al lado y le pasan el **foco**.

**El marcador queda fijo** (`sticky`) debajo de la barra de arriba. Las celdas llevan `scroll-margin-top`: cuando el teclado
llega a una que está fuera de la vista, el navegador la frena antes de que el marcador la tape. La fila donde se escribe se
resalta con `focus-within`, que se activa si el foco está en cualquier elemento de adentro: no hace falta estado de React.

**Una pantalla por partido:** `/partidos/ver?id=5` y no `/partidos/ver/5`. El front se compila a archivos, y haría falta uno
por partido. `ConId` lee el id de la dirección, dentro de `Suspense`: al compilar todavía no se conoce.

**Subir un archivo:** no entra en un JSON, así que viaja como `FormData` (`useImportacionLista`). La API devuelve lo que
leyó, y el front lo manda otra vez para la vista previa y para confirmar: la API no guarda nada entre un paso y otro.

**Una tanda de planillas** (`components/importacion/`) es una lista de archivos, cada uno con su **estado** ("Listo para
revisar", "Rechazado", "Importado"...). La pantalla solo dibuja esa lista. Los archivos van de a uno por pedido, con un
`for` y `await`: así ninguno choca con el límite de tamaño de la web del Hito 5, y el que falla no frena a los demás.

**La sesión decide la pantalla.** `MarcoInterno` lleva al login si no hay nadie, y `MarcoAcceso` lleva a Inicio si hay
alguien. Por eso el login solo inicia la sesión y no navega: al cambiar la sesión, el marco redibuja y redirige solo.

**La guía de uso** es `src/assets/guia.md`, el mismo archivo que mostraba Flet. La página es un componente de servidor: lee el
archivo al compilar y lo deja escrito en el HTML. Para corregirla se edita ese archivo, y no hay una segunda copia.

## 8. Tests y CI

`npm test` corre **Vitest**, que es como `pytest`. Los componentes se dibujan en `jsdom`, un navegador de mentira en
memoria, y se buscan como los busca una persona: por su texto o su función (`getByRole("button", { name: "Guía" })`).

**Los E2E** (`web/e2e/`) usan **Playwright**: abre un navegador de verdad, hace clic y escribe como una persona. Atrás
están la API real y el front compilado, con una base temporal (`e2e/servidor.py`). Encuentran lo que los otros no ven: por
ejemplo, que Next en Windows guardaba mal unos archivos y cada clic recargaba la página (`scripts/arreglar-export.mjs`).
Son pocos y recorren un camino entero; los casos chicos van en Vitest, que es mucho más rápido.

- Se corren con `make web_e2e`. Si uno falla, `npx playwright show-trace <archivo>` muestra cada paso con su captura.
- Corren de a uno: la API tiene una sola sesión abierta.
- En Windows usan el Edge instalado; en el CI, Chromium.

El job `web` del CI corre ESLint, TypeScript, Vitest y el build, en paralelo con los de Python. En la PC:
`make web_check`. Los E2E van en el job `e2e`; si fallan, el reporte queda para bajar en la página de la corrida.

Para probar algo que usa la API, `simularApi` (`tests/api-falsa.tsx`) reemplaza a `fetch` y contesta lo que diga el test.
