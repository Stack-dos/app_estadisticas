# El front en Next.js

> Cómo está armada la interfaz nueva de StatsPro y los conceptos para entenderla. Código: `web/`. Historia: US-237.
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

**Una ruta es una carpeta.** `app/clubes/page.tsx` es la pantalla `/clubes`. Un `layout.tsx` envuelve a todas las que
están en su carpeta: ahí va lo que se repite, como el menú.

**Comparación con Flet:**

| Flet | Next.js |
|---|---|
| `estilo.py` | `app/globals.css` |
| `components/` | `components/` |
| `router.py` | las carpetas de `app/` |
| `page.update()` | no hace falta: React redibuja solo cuando cambia un estado |

## 2. Exportación estática

`npm run build` deja en `out/` archivos HTML, CSS y JS sueltos (`output: "export"`). En la PC del usuario no hay Node: la
ventana abre esos archivos y todos los datos salen de la API.

Por eso **no se puede usar nada que necesite un servidor de Next**: *Server Actions*, cookies, *rewrites* o rutas con un
id que no se conoce al compilar (`/partidos/[id]`). Para el detalle de algo, el id va como parámetro: `/partidos/ver?id=5`.

**Componentes de servidor y de cliente.** Un componente corre al compilar, salvo que su archivo empiece con
`"use client"`. Lo necesita el que usa estado, eventos o el navegador (`onClick`, `useState`, `localStorage`).

## 3. El tema

`app/globals.css` es el único lugar con colores. Cada uno es un **rol**, no un color: `bg-primary`, `text-destructive`.
Cambiar de modo es cambiar el valor de los roles, y ninguna pantalla se entera.

- La paleta es la "Pizarra" de la US-111, con los nombres que usa shadcn/ui.
- **Oscuro por defecto:** el HTML ya sale con la clase `dark`. `SCRIPT_TEMA` la saca, antes de dibujar, si se eligió el
  claro. Hacerlo desde React llegaría tarde y se vería un destello.
- **El naranja del logo (`marca`)** va en un solo botón por pantalla. No es para estados.
- `tests/tema.test.ts` lee el CSS y verifica el contraste AA de cada par de fondo y texto en los dos modos.

**Límite conocido:** el modo elegido se guarda en `localStorage`, que es por dirección, y la dirección incluye el puerto.
En el escritorio el puerto cambia en cada arranque, así que ahí se recuerda solo hasta cerrar la app. Guardarlo de forma
permanente es de la US-401.

## 4. Tests y CI

`npm test` corre **Vitest**, que es como `pytest`. Los componentes se dibujan en `jsdom`, un navegador de mentira en
memoria, y se buscan como los busca una persona: por su texto o su función (`getByRole("button", { name: "Guía" })`).

El job `web` del CI corre ESLint, TypeScript, Vitest y el build, en paralelo con los de Python. En la PC:
`make web_check`.
