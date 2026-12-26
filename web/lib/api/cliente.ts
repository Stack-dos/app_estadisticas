import createClient from "openapi-fetch";

import { errorDeRespuesta, errorSinConexion } from "@/lib/api/errores";
import type { paths } from "@/lib/api/esquema";
import { leerToken } from "@/lib/api/token";

/**
 * El cliente de la API. Las rutas, lo que se manda y lo que vuelve estan tipados desde FastAPI (`make tipos_api`): una
 * ruta mal escrita o un campo que falta no compila.
 *
 *     const club = await pedir(api.POST("/api/clubes", { body: { nombre: "Atenas" } }));
 *
 * La URL base es la de la ventana: la misma direccion sirve el front y la API.
 */
export const api = createClient<paths>({
  baseUrl: typeof window === "undefined" ? "" : window.location.origin, // sin `window` al compilar
  fetch: (pedido) => globalThis.fetch(pedido),
});

api.use({
  onRequest({ request }) {
    const token = leerToken();
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
  },
  async onResponse({ response }) {
    if (!response.ok) throw await errorDeRespuesta(response);
  },
  // `fetch` solo falla si no hubo respuesta: la API no esta
  onError: () => errorSinConexion(),
});

/** Espera la respuesta y devuelve los datos. Si algo sale mal lanza `ErrorApi`; los endpoints 204 dan `undefined`. */
export async function pedir<Datos>(respuesta: Promise<{ data?: Datos }>): Promise<Datos> {
  return (await respuesta).data as Datos;
}
