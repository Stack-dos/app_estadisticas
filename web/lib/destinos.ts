import { FileUp, House, Shield, Trophy, Users, type LucideIcon } from "lucide-react";

import { IconoBasquet } from "@/components/icono-basquet";

/** Una entrada del menu lateral. */
export interface Destino {
  ruta: string;
  texto: string;
  icono: LucideIcon;
  /** Pantallas sin entrada propia que marcan esta: "Categorías" se ve dentro de "Torneos". */
  subrutas?: readonly string[];
}

/** Las mismas secciones y rutas que en Flet (`menu_lateral.py`). Una seccion nueva agrega su fila aca. */
export const DESTINOS: readonly Destino[] = [
  { ruta: "/inicio", texto: "Inicio", icono: House },
  { ruta: "/clubes", texto: "Mis clubes", icono: Shield },
  { ruta: "/jugadores", texto: "Jugadores", icono: Users },
  {
    ruta: "/partidos",
    texto: "Partidos",
    icono: IconoBasquet,
    subrutas: ["/partidos/cargar", "/partidos/editar", "/partidos/ver"],
  },
  // Va aparte de Partidos y sin pedir club activo: la planilla puede ser de dos clubes ajenos (US-217)
  { ruta: "/partidos/importar", texto: "Importar planilla", icono: FileUp },
  {
    ruta: "/competencias",
    texto: "Torneos",
    icono: Trophy,
    subrutas: ["/categorias", "/inscripciones", "/listas"],
  },
];

/** La entrada que se marca en el menu. Las pantallas de afuera, como la guia, no tienen. */
export function destinoDe(rutaActual: string): Destino | undefined {
  const ruta = rutaActual.replace(/(.)\/$/, "$1"); // el build agrega la barra final y `next dev` no
  return DESTINOS.find((destino) => [destino.ruta, ...(destino.subrutas ?? [])].includes(ruta));
}
