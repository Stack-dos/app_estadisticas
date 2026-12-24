# ADR-014: Una Interfaz Web para Escritorio y Navegador (pywebview + Next.js + FastAPI)

- **Estado**: Aprobado y confirmado por el spike de la US-235 (`docs/spike/spike_interfaz_web.md`).
- **Fecha**: 2026-12-24
- **Reemplaza en parte a**: ADR-002 (Flet deja de ser el framework de UI a partir de la v1.1.0)

## Contexto

La v1.1.0 cierra la H2-E1 con todas las pantallas en Flet (ADR-002). Al usarlo aparecieron dos
límites:

- **Todas las apps se ven iguales.** Flet da pocos estilos, casi nada de animaciones y ninguna
  forma de salir del aspecto genérico de Material. Otra app hecha con Flet terminó con el mismo
  formato.
- **Mobile es la parte más débil.** El APK de la US-404 dependía de Flet en Android, y el modo en
  vivo, el jugada por jugada y el mapa de tiro (Hito 7) necesitan una interfaz rápida y táctil.

Además, después de comparar con otras apps de estadística (FIBA LiveStats, Swish, GameChanger), el
producto quiere tener **las dos cosas**: el instalador de escritorio, que trabaja sin internet, y
una web a la que se entra desde cualquier dispositivo. No hay presupuesto para hosting: la web tiene
que entrar en los planes gratis de **Vercel** (Hobby) y **Supabase** (Free).

Lo que hay que conservar: `dominio`, `aplicacion`, `ingest`, los repositorios SQLite, las
migraciones y los tests. Son la mayor parte del trabajo hecho, y ninguna de esas capas depende de
Flet.

## Alternativas Consideradas

1. **Seguir con Flet y terminar la app de PC.** Sin costo de aprendizaje. Cada pantalla nueva
   (líderes, comparativas, tablero) se rehace después si llega la web, y el límite visual sigue.
2. **Otra UI de escritorio en Python (PySide6/Qt).** Se ve mejor que Flet, pero sigue siendo una
   interfaz solo de escritorio: la web sería una segunda interfaz completa.
3. **Una interfaz web compartida, en una ventana nativa (elegida).** Una sola app Next.js. En el
   escritorio se abre con **pywebview** y le habla a una API FastAPI local. En la web se sirve
   desde Vercel con la misma API en funciones Python.
   - **Tauri** como ventana: moderna y con actualizador, pero suma Rust. Como Python viaja igual
     adentro (como _sidecar_), no achica el instalador.
   - **Electron** como ventana: muy probado, pero el instalador pasa los 100 MB y suma Node en
     tiempo de ejecución.
4. **Solo una PWA instalable.** Una sola interfaz y nada que empaquetar, pero el navegador no
   corre Python: los lectores de planillas y las reglas se tendrían que reescribir en TypeScript.

## Decisión Tomada

**Una interfaz, una API, dos lugares donde corre.**

```
             MISMA interfaz Next.js (static export)
             MISMA API FastAPI (src/infraestructura/api/)
             MISMOS casos de uso (dominio + aplicacion)
                    │                         │
         ┌──────────┴──────────┐   ┌──────────┴───────────┐
         │ ESCRITORIO          │   │ WEB (Hito 5)         │
         │ ventana pywebview   │   │ Vercel Hobby         │
         │ API en 127.0.0.1    │   │ API en funciones     │
         │ repos SQLite        │   │ repos Postgres       │
         │ sin internet        │   │ Supabase Auth + RLS  │
         └─────────────────────┘   └──────────────────────┘
```

- **Front:** Next.js con `output: 'export'` (sitio estático), para que el mismo build se abra en
  pywebview y se sirva en Vercel. No se usan funciones de Next que necesiten un servidor Node
  (Server Actions, rutas API de Next): la lógica vive en la API de Python. Componentes con
  Tailwind y shadcn/ui. El modo oscuro es el que se verifica primero.
- **API:** FastAPI, como un adaptador de entrada más de la arquitectura hexagonal. Cada punto de
  entrada arma su _composition root_: el escritorio inyecta los repositorios SQLite actuales; la
  web, repositorios Postgres nuevos. La interfaz solo cambia la URL base.
- **Escritorio:** un proceso Python que levanta la API en `127.0.0.1` en un puerto libre y abre
  la ventana con pywebview (WebView2 en Windows, WebKitGTK en Linux). Se empaqueta con
  PyInstaller (`onedir` más un instalador; `onefile` no cumple el NFR-5, ver el spike) en lugar de `flet build`. El aviso de versión nueva y la copia antes de migrar se
  conservan.
- **Seguridad de la API local:** escucha solo en `127.0.0.1` y exige un token aleatorio que se
  genera en cada arranque y se le pasa a la ventana. Así otro programa de la PC no puede llamarla.
- **Flet queda congelado en la v1.1.0.** Recibe correcciones de errores hasta que la interfaz
  nueva tenga todas las pantallas actuales (H2-E2, v1.2.0). Las pantallas que faltan del Hito 2 y
  todas las siguientes se hacen solo en la interfaz nueva.
- **Web (Hito 5):** Next.js y las funciones Python en Vercel, Postgres y Auth en Supabase. Los
  archivos se leen en memoria y se descartan: no se guarda ninguna planilla. La _service key_ de
  Supabase vive solo en las variables de entorno de Vercel. La sincronización con el escritorio
  sigue el ADR-012, que se revisa en ese hito.

### Qué cambia en otros ADR

- **ADR-002:** reemplazado a partir de la v1.1.0. Flet solo se mantiene en esa versión.
- **ADR-007 (matplotlib):** los gráficos de pantalla pasan a una librería del front, a decidir en
  la US-301. matplotlib puede seguir para las imágenes de los PDF.
- **ADR-005 (reportlab)** y **ADR-012** no cambian por esta decisión.

### Riesgos que valida el spike (US-235)

- Que pywebview abra el build estático de Next.js en Windows y Linux, y que el `.exe` de
  PyInstaller arranque en menos de 3 s (NFR-5).
- Que la API local con el token funcione sin abrir el firewall de Windows.
- Que una función Python de Vercel pueda importar `src/` (lectores y casos de uso) dentro de sus
  límites del plan Hobby. Si no puede, el código compartido se empaqueta de otra forma antes del
  Hito 5.

Si el spike falla en lo del escritorio, se vuelve a Flet y esta decisión se reescribe.

## Ventajas y Desventajas

### Ventajas

- Escritorio y web comparten interfaz, API y casos de uso: mantener los dos cuesta un poco más que
  uno, no el doble.
- La interfaz deja de ser genérica: CSS, animaciones y componentes modernos.
- `dominio`, `aplicacion`, `ingest`, la persistencia y sus tests no se tocan. Agregar la API y los
  repositorios Postgres es justo lo que la arquitectura hexagonal promete.
- La web entra en planes gratis: el escritorio no necesita servidor, y la web usa Vercel Hobby y
  Supabase Free.
- El modo en vivo y el mapa de tiro (Hito 7) quedan en una tecnología pensada para pantallas
  táctiles.

### Desventajas

- Dos lenguajes en el proyecto: hay que aprender TypeScript, React y Next.js, además de FastAPI.
- Se rehacen las pantallas de Flet de la v1.1.0 (la H2-E2 entera).
- La API local agrega piezas que Flet no tenía: puerto, token y el proceso de la API.
- `output: 'export'` limita a Next.js a un sitio estático.
- Vercel Hobby es solo para uso no comercial, y Supabase Free pausa el proyecto después de una
  semana sin uso. Si el proyecto cobra o crece, hay que pagar un plan.
