import type { components } from "@/lib/api/esquema";

type ErrorRespuesta = components["schemas"]["ErrorRespuesta"];

/** Errores que no vienen de la API: el pedido no llego a ella, o respondio otra cosa. */
export const CODIGO_SIN_CONEXION = "sin_conexion";
export const CODIGO_TOKEN_INVALIDO = "token_invalido";
export const CODIGO_SESION_REQUERIDA = "sesion_requerida";

const MENSAJE_SIN_CONEXION = "StatsPro no responde. Cerrá la aplicación y volvé a abrirla.";
const MENSAJE_TOKEN = "Esta ventana no está conectada con StatsPro. Cerrala y abrí la aplicación desde su ícono.";

/**
 * Lo unico que lanza el cliente de la API. `message` es para mostrar tal cual; para decidir algo se usa `codigo`, que
 * no cambia si se corrige un texto.
 */
export class ErrorApi extends Error {
  readonly name = "ErrorApi";

  constructor(
    readonly codigo: string,
    mensaje: string,
    /** Codigo HTTP; 0 si no hubo respuesta. */
    readonly estado: number,
    /** Para buscar en el log todo lo que paso en ese pedido. */
    readonly correlationId: string | null = null,
    readonly campos: { campo: string; detalle: string }[] = [],
  ) {
    super(mensaje);
  }
}

export const errorSinConexion = (estado = 0) => new ErrorApi(CODIGO_SIN_CONEXION, MENSAJE_SIN_CONEXION, estado);

/** Un dato que no llega a mandarse, porque la API ni siquiera podria leerlo. */
export const errorDeDato = (mensaje: string) => new ErrorApi("dato_invalido", mensaje, 422);

const esErrorRespuesta = (cuerpo: unknown): cuerpo is ErrorRespuesta =>
  typeof cuerpo === "object" && cuerpo !== null && "codigo" in cuerpo && "mensaje" in cuerpo;

/** Convierte una respuesta de error en `ErrorApi`. */
export async function errorDeRespuesta(respuesta: Response): Promise<ErrorApi> {
  const cuerpo: unknown = await respuesta.json().catch(() => null);
  // Todos los errores de la API tienen la misma forma. Si no la tiene, contesto otro: con la API apagada, `next dev`
  // devuelve un 500 propio.
  if (!esErrorRespuesta(cuerpo)) return errorSinConexion(respuesta.status);
  const mensaje = cuerpo.codigo === CODIGO_TOKEN_INVALIDO ? MENSAJE_TOKEN : cuerpo.mensaje;
  return new ErrorApi(cuerpo.codigo, mensaje, respuesta.status, cuerpo.correlation_id ?? null, cuerpo.campos);
}
