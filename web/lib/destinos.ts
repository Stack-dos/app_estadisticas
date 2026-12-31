/** Una entrada del menu. */
export interface Destino {
  ruta: string;
  texto: string;
  /** Pantallas sin entrada propia que marcan esta: "Categorías" se ve dentro de "Torneos". */
  subrutas?: readonly string[];
  /** Trabaja sobre el club activo: sin uno, lleva a "Mis clubes". */
  conClub?: true;
}

/** Las mismas secciones y rutas que en Flet (`menu_lateral.py`), en el orden de uso. Una nueva agrega su fila aca. */
export const DESTINOS: readonly Destino[] = [
  { ruta: "/inicio", texto: "Inicio" },
  {
    ruta: "/partidos",
    texto: "Partidos",
    subrutas: ["/partidos/cargar", "/partidos/editar", "/partidos/ver"],
    conClub: true,
  },
  { ruta: "/jugadores", texto: "Jugadores", conClub: true },
  {
    ruta: "/competencias",
    texto: "Torneos",
    subrutas: ["/categorias", "/inscripciones", "/listas"],
    conClub: true,
  },
  // Va aparte de Partidos y sin pedir club activo: la planilla puede ser de dos clubes ajenos (US-217)
  { ruta: "/partidos/importar", texto: "Importar planilla" },
  { ruta: "/clubes", texto: "Mis clubes" },
];

/** La entrada que se marca en el menu. Las pantallas de afuera, como la guia, no tienen. */
export function destinoDe(rutaActual: string): Destino | undefined {
  const ruta = rutaActual.replace(/(.)\/$/, "$1"); // el build agrega la barra final y `next dev` no
  return DESTINOS.find((destino) => [destino.ruta, ...(destino.subrutas ?? [])].includes(ruta));
}
