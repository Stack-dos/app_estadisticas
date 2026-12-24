# Spike: Una Pantalla con pywebview, Next.js y FastAPI (US-235)

| Campo           | Valor                                                                                  |
| --------------- | -------------------------------------------------------------------------------------- |
| Estado          | Terminado: **se sigue con la épica H2-E4**                                             |
| Fecha           | 2026-12-24                                                                             |
| Rama            | `spike/us-235` (prototipo descartable, no se mergea)                                   |
| Relacionado con | ADR-014 (interfaz web), NFR-5 (arranque < 3 s), US-236 (API local), US-237 (front)     |
| Entregable      | Este documento. El prototipo queda en la rama solo como referencia                     |

---

## 1. Pregunta

> **¿Funciona la combinación del ADR-014 (Next.js estático + API FastAPI + ventana pywebview,
> empaquetada con PyInstaller) en el escritorio, y puede una función Python de Vercel usar el
> código de `src/` para la web del Hito 5?**

Si fallaba lo del escritorio (AC1 a AC3), se volvía a Flet y la épica se borraba.

## 2. Qué se construyó

Un prototipo de una sola pantalla, la lista de Partidos, sobre una **copia** de una base real
(148 partidos). Nada de `dominio`, `aplicacion`, `ingest` ni la persistencia se modificó.

| Pieza             | Archivo en la rama del spike  | Qué hace                                                                                   |
| ----------------- | ----------------------------- | ------------------------------------------------------------------------------------------ |
| API               | `spike/api.py`                | FastAPI con `GET /api/partidos`, que llama a `ListarPartidosPorClubUseCase.ejecutar(None)`. Exige el token y sirve el front con `StaticFiles` |
| Arranque de la API | `spike/servidor.py`          | Abre el socket en `127.0.0.1` con puerto 0 (lo elige el sistema) y genera el token con `secrets.token_urlsafe(32)` |
| Front             | `spike/web/`                  | Next.js 16.5 con `output: "export"`. Una página cliente que lee `?t=<token>`, lo pasa a `sessionStorage`, lo saca de la URL y pide `/api/partidos` |
| Ventana           | `spike/main.py`               | Corre uvicorn en un hilo *daemon*, espera a que atienda y abre pywebview en `http://127.0.0.1:<puerto>/?t=<token>` |
| Mediciones        | `spike/medir.ps1`, `spike/medir_linux.sh` | Miden desde que se lanza el proceso hasta que la tabla tiene filas            |
| Web               | `spike/vercel/`               | Función Python de Vercel que importa `src/infraestructura/ingest` y lee los fixtures anonimizados |

Front y API salen del **mismo origen** (`127.0.0.1:<puerto>`), así que no hay CORS ni URL base
que configurar en el escritorio: el front pide rutas relativas (`/api/...`).

## 3. Resultados por criterio

### AC1 — Escritorio ✅

El `.exe` de PyInstaller abre la ventana de pywebview (WebView2) con el build estático de Next.js
y muestra los 148 partidos a través de la API local.

### AC2 — Arranque ✅ con `onedir`

Medido desde afuera del proceso: desde que se lanza el `.exe` hasta que la tabla tiene filas.
Cuatro corridas seguidas en Windows 11, en la PC de desarrollo.

| Empaquetado | 1.ª corrida | Siguientes      | Tamaño              |
| ----------- | ----------- | --------------- | ------------------- |
| `onedir`    | **1,35 s**  | 1,29 a 1,30 s   | carpeta de 68 MB    |
| `onefile`   | **3,70 s**  | 1,90 a 1,92 s   | un archivo de 36 MB |

`onefile` se descomprime en una carpeta temporal en cada arranque: ~0,7 s con caché y ~2,5 s la
primera vez, probablemente porque Windows Defender revisa cada archivo nuevo. **No cumple el
NFR-5 en la primera corrida.** `onedir` también genera un `.exe` (dentro de su carpeta) y se
distribuye con un instalador, como la mayoría de las apps de Windows.

Linux (WSL con Ubuntu 26.04 y WebKitGTK 2.52, corriendo con Python, sin empaquetar):

| 1.ª corrida | Siguientes     |
| ----------- | -------------- |
| 3,15 s      | 1,12 a 1,17 s  |

La primera es lenta porque el repo está en `/mnt/c` (el disco de Windows, lento desde WSL) y
porque GTK y WebKit se cargaban por primera vez. WSLg dibuja la ventana por escritorio remoto, así
que es un número aproximado. El AC2 solo pide anotarlo.

**Límites de la medición:** la PC tiene Python instalado. El `.exe` no lo usa, porque lleva el
suyo, pero no se probó en una PC limpia ni justo después de reiniciar. Se acordó medir así para
no tener que habilitar Windows Sandbox.

### AC3 — API local ✅

| Prueba                          | Resultado                                  |
| ------------------------------- | ------------------------------------------ |
| Pedido sin token                | 401                                        |
| Token equivocado                | 401                                        |
| Token correcto                  | 200                                        |
| Pedido desde la IP de la red local | no conecta                              |
| `netstat`                       | escucha solo en `127.0.0.1`, no en `0.0.0.0` |
| Reglas de firewall para el `.exe` después de las corridas | 0             |

Windows pide permiso en el firewall cuando un programa escucha en la red. Escuchando solo en
`127.0.0.1` no lo pide. El token se compara con `secrets.compare_digest`, que tarda lo mismo
acierte o no.

### AC4 — Web ✅

Se subió la función a Vercel, en un equipo con plan **Hobby**, y se borró al terminar.

| Pedido                    | Resultado                                                        | Tiempo |
| ------------------------- | ---------------------------------------------------------------- | ------ |
| `?formato=xlsx`           | 200, el partido y sus 12 + 12 jugadores                          | 0,58 s |
| `?formato=pdf`            | 200, lo mismo leído con pdfplumber                               | 0,59 s |

Vercel corre Python 3.12.16 en Linux, instala `openpyxl` y `pdfplumber` sin problemas, y
`ingest` funciona **sin cambios**. Importarlo tarda ~0,4 s; leer el PDF, 0,1 s.

**Cómo entra el código compartido:** la función solo ve los archivos de la carpeta que se sube.
En el spike, un script (`preparar.sh`) copia `src/` (sin la GUI de Flet) junto a la función, y
`vercel.json` lo incluye con `includeFiles`. Alcanza con eso: no hace falta publicar `src/` como
paquete aparte. Para el Hito 5 conviene no copiar a mano: configurar el *Root Directory* del
proyecto en Vercel y un `.vercelignore` en el repo. Esa decisión queda para ese hito.

No se midió el arranque en frío de la función ni el tamaño final del paquete. Con estas
dependencias debería quedar lejos del límite de Vercel.

### AC5 — Decisión: **se sigue con la épica H2-E4**

Los cuatro riesgos del ADR-014 quedaron cubiertos. Se empaqueta con **PyInstaller `onedir` más
un instalador**, y `onefile` se descarta por el arranque.

## 4. Problemas encontrados

Los cuatro aparecieron recién al empaquetar o al subir a Vercel. Con Python instalado, todo andaba.

1. **yoyo no encuentra el backend de SQLite en el `.exe`.** El error es `Unrecognised database
   connection scheme 'sqlite'`. yoyo busca sus backends en los *entry points* de sus metadatos
   (`yoyo_migrations-*.dist-info`), y PyInstaller no copia esos metadatos por defecto. **Arreglo:**
   `--copy-metadata yoyo-migrations`.
2. **Sin consola, un error en el hilo de la API colgaba la app sin decir nada.** El hilo moría,
   `servidor.started` nunca pasaba a `True`, y la espera no tenía límite. **Arreglo:** la espera
   tiene un límite y revisa que el hilo siga vivo. `threading.excepthook` y `logging.basicConfig(...,
   force=True)` mandan las excepciones y los logs de uvicorn a un archivo. Hace falta `force=True`
   porque la app ya configura sus *handlers* (US-110).
3. **uvicorn se cae sin consola** si usa su configuración de logs por defecto, porque llama a
   `sys.stdout.isatty()` y en un `.exe` sin consola `sys.stdout` es `None`. **Arreglo:**
   `uvicorn.Config(app, log_config=None)`.
4. **En Vercel, FastAPI veía otra ruta.** El *rewrite* de `vercel.json` manda `/api/*` a
   `/api/index`, y FastAPI recibe esa ruta, no la original. **Arreglo en el spike:** registrar el
   endpoint también en `/api/index`. En el Hito 5, revisar la configuración de FastAPI que Vercel
   detecta sola, que no necesita el *rewrite*.

Otros detalles:

- `create-next-app` activa por defecto `cacheComponents` y `partialPrefetching`, que necesitan un
  servidor Node. Hay que sacarlos con `output: "export"`.
- En WSL, `uv sync` vuelve a crear el venv con un Python suyo, que no ve el PyGObject de apt.
  Hay que fijar `UV_PYTHON=/usr/bin/python3` y crear el venv con `--system-site-packages`.
- En Linux, pywebview necesita `gir1.2-webkit2-4.1` (apt). En Windows 11, WebView2 ya viene
  instalado.

## 5. Qué llevar a las historias siguientes

**US-236 (API local):**

- El arranque de `servidor.py` (socket en `127.0.0.1`, puerto 0, token por arranque) y el
  middleware del token sirven como punto de partida.
- Una conexión SQLite **por pedido**: FastAPI corre los endpoints que no son `async` en un grupo de
  hilos, y una conexión `sqlite3` solo funciona en el hilo que la creó.
- El arranque de la app (migraciones y vistas) va en el *lifespan* de FastAPI. `on_event` está
  obsoleto.
- Los errores de validación tienen que devolver 400 o 422, no 200 con un error adentro como en el
  prototipo de Vercel.
- Que las excepciones del hilo de la API y los logs de uvicorn vayan al log de la app (problemas 2 y 3).

**US-237 (front):** `output: "export"` sin las opciones de servidor; rutas relativas a `/api/`; el
token por URL a `sessionStorage`. Falta decidir si el token se pasa por la URL, por el `js_api` de
pywebview o por una cookie: en el spike la URL alcanzó.

**Empaquetado (reemplaza a `flet build`):** PyInstaller `onedir` con `--noconsole`, `--copy-metadata
yoyo-migrations`, `web/out` y `infraestructura/persistencia/sql` como `--add-data`, y un instalador
(por ejemplo Inno Setup). Revisar el tamaño: 68 MB con dependencias que el escritorio nuevo ya no
necesita, como Flet.

## 6. Cómo repetirlo

Todo está en la rama `spike/us-235`. La base del spike es una copia en `spike/datos/`, que no
entra a git.

```powershell
# API sola (paso 2): imprime el puerto y el token
cd src; $env:PYTHONPATH="../spike"; uv run --group spike python ../spike/servidor.py

# Front (paso 3)
cd spike/web; npm install; npm run build

# Ventana con Python (paso 4)
cd src; $env:PYTHONPATH="../spike"; uv run --group spike python ../spike/main.py

# .exe onedir y medición (paso 5), desde src/ con $R = la raíz del repo
uv run --group spike pyinstaller ../spike/main.py --noconfirm --noconsole --onedir --name StatsProSpike `
  --paths "$R/spike" --paths "$R/src" --copy-metadata yoyo-migrations `
  --add-data "$R/spike/web/out;web/out" `
  --add-data "$R/src/infraestructura/persistencia/sql;infraestructura/persistencia/sql" `
  --distpath "$R/spike/dist" --workpath "$R/spike/build" --specpath "$R/spike"
.\spike\medir.ps1 -Exe .\spike\dist\StatsProSpike\StatsProSpike.exe

# Linux (paso 6), dentro de WSL con gir1.2-webkit2-4.1 instalado
bash spike/medir_linux.sh 4

# Vercel (paso 7)
bash spike/vercel/preparar.sh; cd spike/vercel/.deploy/statspro-spike; npx vercel deploy --prod
```
