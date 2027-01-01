# La API local — HTTP, FastAPI y cómo se conecta con los casos de uso

> Guía de referencia de `src/infraestructura/api/` (US-236). Está pensada para alguien que nunca hizo una API: arranca
> por los conceptos y termina en el código del proyecto y en cómo agregar un endpoint.

## Índice

1. [Qué es una API y por qué la necesitamos](#1-qué-es-una-api-y-por-qué-la-necesitamos)
2. [HTTP en cinco minutos](#2-http-en-cinco-minutos)
3. [Qué hace FastAPI](#3-qué-hace-fastapi)
4. [El recorrido de un pedido](#4-el-recorrido-de-un-pedido)
5. [El arranque: puerto, token y hilo](#5-el-arranque-puerto-token-y-hilo)
6. [La conexión a SQLite: una por pedido](#6-la-conexión-a-sqlite-una-por-pedido)
7. [Los errores](#7-los-errores)
8. [La sesión](#8-la-sesión)
9. [Cómo agregar un endpoint](#9-cómo-agregar-un-endpoint)
10. [Cómo se testea](#10-cómo-se-testea)
11. [Errores comunes](#11-errores-comunes)
12. [Los endpoints](#12-los-endpoints)
13. [Importar un archivo](#13-importar-un-archivo)

---

## 1. Qué es una API y por qué la necesitamos

Una **API** (*Application Programming Interface*) es la lista de cosas que un programa le puede pedir a otro, con la
forma exacta de cada pedido y de cada respuesta. Es como el mostrador de un club: pedís "la lista de jugadores" con un
formulario y te la dan. No entrás al archivo ni sabés cómo está ordenado.

**Problema que resuelve.** En la versión de Flet, retirada en la US-242, la pantalla era Python y llamaba al caso de uso
directamente: `crear_club_uc.ejecutar(dto)`. La interfaz actual está hecha en TypeScript y corre en la ventana de
escritorio, que es un navegador embebido (ADR-014). Desde ahí no se puede llamar a una función de Python: hace falta un
idioma en común. Ese idioma es **HTTP** con **JSON**.

```text
Flet (antes): pantalla (Python)     ── llama a la función ──▶  caso de uso ─▶ SQLite
Next.js:      pantalla (TypeScript) ── HTTP + JSON ──▶  API ─▶ caso de uso ─▶ SQLite
```

La API es un **adaptador de entrada** de la arquitectura hexagonal, como lo fueron las pantallas de Flet. No tiene reglas de negocio: si
aparece un `if` sobre básquet en `api/`, está en el lugar equivocado.

Es **local** porque corre en la misma PC que la ventana y nadie de afuera puede entrar. En el Hito 5 la misma API va a
correr en un servidor, con otros repositorios.

## 2. HTTP en cinco minutos

Todo es un **pedido** (*request*) y una **respuesta** (*response*). Este pedido crea un club:

```http
POST /api/clubes HTTP/1.1
Authorization: Bearer 8sKf...        ← encabezado (header): datos sobre el pedido
Content-Type: application/json

{"nombre": "Atenas"}                 ← cuerpo (body)
```

```http
HTTP/1.1 201 Created                 ← código de estado
X-Correlation-ID: 0b6f...

{"idClub": 7, "nombre": "Atenas"}
```

**El método dice qué se quiere hacer** y la ruta, sobre qué:

| Método | Para qué | Ejemplo |
|---|---|---|
| `GET` | leer; no cambia nada | `GET /api/sesion` |
| `POST` | crear, o ejecutar una acción | `POST /api/usuarios` |
| `PUT` | reemplazar algo que ya existe | `PUT /api/sesion/club` |
| `DELETE` | borrar | `DELETE /api/sesion` |

**El código de estado dice cómo salió:** los `2xx` salieron bien, los `4xx` son un problema de quien pide y los `5xx`,
de la API. La tabla completa del proyecto está en la [sección 7](#7-los-errores).

## 3. Qué hace FastAPI

**FastAPI** es una librería de Python para escribir APIs. La idea central: escribís una función común con los tipos
anotados, y de esos tipos saca todo lo demás.

```python
@router.put("/sesion/club")
def elegir_club_activo(pedido: ElegirClubPedido, usuario: UsuarioActual, deps: Deps) -> SesionRespuesta:
    deps.sesion.set_active_club(deps.cambiar_club_uc.ejecutar(usuario.idUsuario, pedido.idClub))
    return _estado(deps.sesion)
```

1. **Ruteo.** El decorador `@router.put(...)` conecta ese método y esa ruta con la función.
2. **Validación.** `pedido` es una dataclass, así que FastAPI la arma con el JSON del cuerpo. Si falta `idClub` o no es
   un número, responde 422 y la función ni se ejecuta. Ese trabajo lo hace **Pydantic**.
3. **Inyección de dependencias.** `usuario` y `deps` no vienen en el pedido: su tipo lleva un `Depends(...)`, que le
   dice a FastAPI qué función llamar para conseguirlos. Es la misma idea que recibir los repositorios por constructor.
4. **Serialización.** El `-> SesionRespuesta` alcanza para convertir el resultado a JSON.
5. **Documentación.** Con los mismos tipos genera `/openapi.json` (una descripción de la API que otro programa puede
   leer) y `/docs` (una página para probarla). La US-237 va a poder generar el cliente de TypeScript desde ahí.

Por eso **los DTO sirven tal cual**: ya eran dataclasses con tipos. Solo hay clases nuevas (`...Pedido`,
`...Respuesta`) cuando la pantalla junta cosas que ningún DTO junta, como el login más la casilla "Recordarme".

**Uvicorn** es el otro componente. FastAPI sabe *qué* responder, pero no abre puertos: el servidor que escucha en la red
y le pasa los pedidos es uvicorn. Se entienden con un estándar llamado **ASGI**.

## 4. El recorrido de un pedido

```text
navegador
   │  PUT /api/sesion/club
   ▼
uvicorn                    recibe los bytes en 127.0.0.1:<puerto>
   ▼
MiddlewareAccion           abre el correlation_id, loguea inicio y fin, atrapa lo inesperado
   ▼
MiddlewareToken            ¿trae el token? si no: 401 y termina acá
   ▼
FastAPI                    busca la ruta y valida el cuerpo
   ▼
exigir_sesion              ¿hay alguien logueado? si no: 401
obtener_deps               abre la conexión y arma los casos de uso
   ▼
elegir_club_activo         llama al caso de uso
   ▼
obtener_deps               cierra la conexión
   ▼
respuesta JSON
```

Un **middleware** es una capa que envuelve a todas las demás: ve cada pedido antes que nadie y cada respuesta al final.
Sirve para lo que vale para toda la API. Si el token se pidiera en cada endpoint, un día alguien se lo olvidaría en uno.

`MiddlewareAccion` cumple el rol que tenía `ejecutar_mostrando_errores` en Flet: cada pedido es una acción del usuario
(ADR-011). El log guarda el método y la ruta, pero **no los parámetros** (`?texto=...`): ahí puede viajar el nombre de
un jugador.

## 5. El arranque: puerto, token y hilo

`ServidorLocal` (`servidor.py`) hace tres cosas:

- **Escucha en `127.0.0.1`**, la dirección que significa "esta misma PC". Otra computadora de la red no puede conectarse,
  y por eso Windows no pide permiso en el firewall. Pide el **puerto 0**, que quiere decir "el que esté libre".
- **Genera un token** distinto en cada arranque. Escuchar en `127.0.0.1` no alcanza: cualquier otro programa de la PC, o
  una página abierta en el navegador, podría mandar pedidos ahí. Solo quien recibió el token puede usar la API.
- **Corre en otro hilo**, porque la ventana necesita el principal. Si ese hilo se muere (por ejemplo, porque falló una
  migración), avisa con `ServidorNoArrancoError` en vez de quedarse esperando.

Antes de aceptar el primer pedido corre el **lifespan** de `app.py`: migra la base, recrea las vistas y restaura la
sesión recordada.

## 6. La conexión a SQLite: una por pedido

En la versión de Flet había una sola conexión para toda la app. En la API no se puede: FastAPI atiende varios pedidos a la vez, cada uno
en un hilo. Si compartieran la conexión, compartirían la **transacción**: el `rollback` de un pedido que falló podría
deshacer lo que otro estaba guardando.

`obtener_deps` lo resuelve con un `yield`:

```python
def obtener_deps(contexto: Contexto) -> Iterator[Dependencias]:
    db = crear_gestor_db(contexto.ruta_db)
    try:
        yield armar_dependencias(db.connect(), contexto.hasher, contexto.sesion)  # acá corre el endpoint
    finally:
        db.close_connection()  # siempre, aunque haya fallado
```

Abrir una conexión a un archivo local cuesta muy poco. `un_solo_hilo=False` hace falta porque FastAPI puede correr
`obtener_deps` en un hilo y el endpoint en otro. Es seguro: la usan de a uno, y siempre dentro del mismo pedido.

## 7. Los errores

Todas las respuestas de error tienen la misma forma:

```json
{
  "codigo": "ClubYaExisteError",
  "mensaje": "Ya existe un club llamado 'Atenas'",
  "correlation_id": "0b6f...",
  "campos": []
}
```

`mensaje` es para el usuario: sale de `registrar_error` (`infraestructura/errores_usuario.py`), que además lo deja en el log. Es el mismo texto que usaba Flet antes de la US-242. `codigo` es
para el programa: el front decide con él y no con el texto, que se puede corregir.

| Estado | Cuándo | `codigo` |
|---|---|---|
| 401 | falta el token | `token_invalido` |
| 401 | no hay nadie logueado: ir al login | `sesion_requerida` |
| 401 | email o contraseña equivocados | `CredencialesInvalidasError` |
| 404 | no existe | el nombre de la excepción, o `http_404` si no existe la ruta |
| 409 | choca con lo que ya hay (repetido, en uso) | el nombre de la excepción |
| 422 | el dato no cumple una regla | el nombre de la excepción |
| 422 | el JSON no tiene la forma esperada | `pedido_invalido`, con el detalle en `campos` |
| 500 | un bug: el traceback va al log, nunca a la respuesta | `error_inesperado` |
| 503 | la base rechazó la escritura; se puede reintentar | `error_persistencia` |

Los endpoints **no tienen `try/except`**: la excepción sube sola y la atrapa el manejador de `errores.py`. Qué código le
toca a cada excepción está en `ESTADO_POR_ERROR`, y un test falla si se agrega una sin decidirlo.

## 8. La sesión

HTTP no tiene memoria: cada pedido llega suelto. En la web se resuelve mandando en cada uno algo que identifica al
usuario. Acá es más simple, porque la app la usa una persona en una PC: hay **un solo `SessionManager`** mientras la API
está prendida, el mismo de la US-106. "Recordarme" sigue guardando `session.json`.

No hay que confundir los dos controles: el **token** dice "este pedido viene de la ventana de StatsPro" y la **sesión**,
"la persona que usa la ventana es Ana". En el Hito 5, con muchos usuarios a la vez, la sesión pasa a Supabase Auth.

## 9. Cómo agregar un endpoint

1. El caso de uso ya existe y está en `Dependencias` (`infraestructura/composicion.py`). Si es nuevo, se agrega ahí.
2. En el archivo del área, dentro de `api/rutas/`:

   ```python
   @router.delete("/{id_club}", status_code=204)
   def eliminar_club(id_club: int, deps: Deps) -> None:
       eliminado(deps.eliminar_club_uc.ejecutar(id_club), "ese club")
   ```

3. Si el archivo es nuevo, su `router` se registra en `app.py`.
4. Si el caso de uso devuelve `None` o `False` para avisar un problema, se pasa por `guardado`, `encontrado` o
   `eliminado` (`resultados.py`). Si lanza una excepción nueva, se le elige un código en `ESTADO_POR_ERROR`.
5. Tests: un pedido correcto y un error de dominio. El de "sin token" ya recorre todas las rutas.

La función es `def`, no `async def`. SQLite es bloqueante: en un `async def` frenaría a todos los demás pedidos. Con
`def`, FastAPI la corre en un hilo aparte.

## 10. Cómo se testea

El **`TestClient`** llama a la app como si fuera por HTTP, sin abrir un puerto. La fixture `api` de
`tests/integration/conftest.py` la abre sobre una base temporal, con el token ya puesto; `api_con_sesion` además tiene un
usuario logueado:

```python
def test_registrar_un_email_repetido_da_409(api_con_sesion):
    respuesta = api_con_sesion.post("/api/usuarios", json=USUARIO)
    assert respuesta.status_code == 409
```

Un solo archivo, `test_api_servidor.py`, levanta uvicorn de verdad: prueba el puerto, el token por la red y el cierre.

**A mano:** `make api` y abrir `/docs` (ver el [RUNBOOK](../../RUNBOOK.md)).

## 11. Errores comunes

- **`401` en todo.** El token cambia en cada arranque: hay que volver a copiarlo.
- **Un endpoint devuelve 500 y no se ve por qué.** El `correlation_id` de la respuesta está en `~/.statspro/logs/app.log`,
  con el traceback.
- **Un manejador de errores sin `async`.** FastAPI lo corre en otro hilo y el log queda sin traceback.
- **Una ruta fija después de una con parámetro.** Las rutas se prueban en orden: si `/clubes/{id_club}` está antes que
  `/clubes/rivales`, "rivales" se toma como un id y da 422. Las fijas van primero.

## 12. Los endpoints

Todas las rutas empiezan con `/api`. Las de "Sesión" y "Versión" responden sin usuario logueado; las demás piden sesión.

| Área | Ruta | Métodos |
|---|---|---|
| Versión | `/version`, `/version/nueva` | `GET` |
| Versión | `/version/omitida` | `POST` |
| Sesión | `/usuarios` | `POST` (registrarse) |
| Sesión | `/sesion` | `GET`, `POST` (login), `DELETE` (cerrar) |
| Sesión | `/sesion/club` | `PUT` (club activo) |
| Clubes | `/clubes` | `GET`, `POST` |
| Clubes | `/clubes/propios`, `/clubes/rivales` | `GET` |
| Clubes | `/clubes/{id}` | `PUT`, `DELETE` (solo rivales) |
| Clubes | `/clubes/{id}/jugadores` | `GET`, `POST` (crear un jugador y sumarlo) |
| Clubes | `/clubes/{id}/inscripciones` | `GET` |
| Jugadores | `/jugadores` | `GET`, `POST` |
| Jugadores | `/jugadores/busqueda?texto=` | `GET` |
| Jugadores | `/jugadores/{id}` | `PUT`, `DELETE` |
| Jugadores | `/jugadores/{id}/boxscore` | `GET` (lo que hizo en cada partido) |
| Jugadores | `/jugadores/{id}/vinculo`, `/jugadores/{id}/vinculo/cierre` | `POST` (alta y baja en un club) |
| Torneos | `/competencias` | `GET`, `POST` |
| Torneos | `/competencias/{id}` | `DELETE` |
| Torneos | `/competencias/{id}/categorias` | `GET` |
| Torneos | `/competencias/{id}/categorias/{id}` | `POST`, `DELETE` |
| Torneos | `/categorias`, `/categorias/{id}` | `GET` y `POST`; `DELETE` |
| Torneos | `/inscripciones`, `/inscripciones/{id}` | `POST`; `DELETE` |
| Torneos | `/inscripciones/{id}/jugadores` | `GET`, `POST` (agregar varios), `DELETE` (vaciar) |
| Torneos | `/inscripciones/{id}/jugadores/{id}` | `DELETE` |
| Partidos | `/partidos?idClub=` | `GET` (sin `idClub`, los de todos), `POST` |
| Partidos | `/partidos/{id}` | `GET`, `PUT`, `DELETE` |
| Partidos | `/partidos/{id}/boxscore`, `/partidos/{id}/totales` | `GET` |
| Partidos | `/clubes/{id}/lideres` | `GET` |
| Importación | `/importacion/listas/lectura`, `.../vista-previa`, `/importacion/listas` | `POST` |
| Importación | `/importacion/planillas/lectura`, `.../vista-previa`, `/importacion/planillas` | `POST` |
| Importación | `/importacion/planillas/recalculo`, `.../repetidas` | `POST` |

**Cómo se eligieron las rutas (REST).** La ruta nombra una *cosa* en plural y el método dice qué hacerle: `DELETE /clubes/7`
y no `POST /borrarClub`. Lo que pertenece a otra cosa cuelga de ella: la lista de buena fe es
`/inscripciones/{id}/jugadores` porque cada inscripción tiene una sola. La baja de un jugador es `POST .../vinculo/cierre`
y no un `DELETE` porque no borra nada: el vínculo queda en la historia, con su fecha de fin.

## 13. Importar un archivo

Un archivo no entra en un JSON. El navegador lo manda como **`multipart/form-data`**, el formato de los formularios con
adjuntos, y FastAPI lo entrega como `UploadFile` (para eso está la dependencia `python-multipart`).

```text
1. lectura        archivo  ─▶  JSON con su contenido        no toca la base
2. vista-previa   ese JSON ─▶  qué se crearía, qué falta    no guarda nada
3. confirmar      ese JSON + lo que eligió el usuario  ─▶   guarda todo o nada
```

**La API no recuerda nada entre un paso y otro** (es *stateless*): el front guarda el JSON y lo vuelve a mandar. La
alternativa era guardar el archivo en la API y devolver un número para referirse a él, pero hay que decidir cuándo
borrarlo, y en el Hito 5 no funciona: en Vercel cada pedido puede caer en una máquina distinta.

Que el JSON pase por el navegador no saltea ninguna regla: al confirmar, el caso de uso valida todo de nuevo.

`archivos.py` guarda los bytes en una carpeta temporal, porque los lectores piden una ruta, y la borra apenas termina de
leer. Del nombre que mandó el navegador usa solo la extensión y el texto para los mensajes: con un nombre como
`../../algo.xlsx` no se puede escribir en otra carpeta.

**Carga masiva:** `lectura` se llama una vez por archivo, así uno roto no frena a los demás. `repetidas` avisa si dos son
el mismo partido, y cada planilla se confirma por separado, en su propia transacción.
