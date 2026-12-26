const CLAVE_TOKEN = "statspro.token";

/**
 * El token que la ventana le paso al front. Llega una sola vez, en la direccion (`/#t=<token>`), y se guarda en
 * `sessionStorage`: sobrevive a recargar la pagina y desaparece al cerrar la ventana.
 *
 * Va despues del `#` y no como `?t=` porque el navegador nunca manda esa parte al servidor: no puede quedar en un log.
 */
export function leerToken(): string | null {
  const recibido = new URLSearchParams(window.location.hash.slice(1)).get("t");
  if (recibido) {
    sessionStorage.setItem(CLAVE_TOKEN, recibido);
    // Se saca de la barra de direcciones, para que no se copie junto con el link
    window.history.replaceState(window.history.state, "", window.location.pathname + window.location.search);
  }
  return sessionStorage.getItem(CLAVE_TOKEN);
}
