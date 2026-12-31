export const CLAVE_TEMA = "statspro.tema";

/**
 * Corre antes de que se dibuje la pagina. El HTML ya viene en oscuro; si se habia elegido el claro, lo cambia aca:
 * hacerlo desde React llegaria tarde y se veria un destello oscuro.
 *
 * Va en su propio archivo porque lo usa el layout, que es un componente de servidor: de un modulo "use client"
 * solo puede importar componentes.
 */
export const SCRIPT_TEMA = `try{if(localStorage.getItem("${CLAVE_TEMA}")==="claro")document.documentElement.classList.remove("dark")}catch{}`;
