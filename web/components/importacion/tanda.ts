import type { Diferencia, Planilla } from "@/lib/api/planillas";
import type { Categoria, Competencia } from "@/lib/api/torneos";
import { cantidad, normalizar } from "@/lib/texto";

/** En que quedo cada archivo, y como se lo muestra. */
export const ESTADOS = {
  leyendo: "Leyendo…",
  listo: "Listo para revisar",
  ambiguos: "Con nombres por resolver",
  repetido: "Repetido en la tanda",
  totales: "Rechazado", // no coincide con TOTALES: se puede recalcular
  rechazado: "Rechazado",
  fallo: "No se pudo importar", // se puede volver a intentar
  yaCargado: "Ya cargado",
  importado: "Importado",
  descartado: "Descartado",
} as const;

export interface Archivo {
  /** Su lugar en la tanda. */
  id: number;
  nombre: string;
  estado: keyof typeof ESTADOS;
  /** Por que quedo asi. */
  causa: string;
  /** `null` si no se pudo leer. */
  planilla: Planilla | null;
  diferencias: Diferencia[];
}

/** A donde van los partidos. Es uno para toda la tanda: la planilla no trae la fecha. */
export interface DestinoTanda {
  fecha: string;
  idCompetencia: number;
  idCategoria: number;
}

export const sePuedeRevisar = ({ estado }: Archivo) => ["listo", "ambiguos", "fallo"].includes(estado);
const pendiente = ({ estado }: Archivo) => ["leyendo", "listo", "ambiguos"].includes(estado);

/** El resumen de una tanda de varios archivos, o `null` si todavia queda algo por revisar. */
export function resumenTanda(tanda: readonly Archivo[]): string | null {
  if (tanda.length < 2 || tanda.some(pendiente)) return null;
  const cuantos = (...estados: Archivo["estado"][]) => tanda.filter((a) => estados.includes(a.estado)).length;
  const partes = [
    cantidad(cuantos("importado"), "importado"),
    cantidad(cuantos("yaCargado"), "ya cargado", "ya cargados"),
    cantidad(cuantos("descartado"), "descartado"),
  ];
  return `Tanda terminada: ${partes.join(", ")} y ${cantidad(cuantos("rechazado", "totales", "repetido", "fallo"), "rechazado")}.`;
}

/**
 * La competencia y la categoria que coinciden con el titulo del archivo. Si ninguna coincide va la primera: es solo una
 * sugerencia. Las dos listas tienen que traer algo.
 */
export function sugerirDestino(
  planilla: Planilla,
  competencias: readonly Competencia[],
  categorias: readonly Categoria[],
): Pick<DestinoTanda, "idCompetencia" | "idCategoria"> {
  const mismoNombre = competencias.filter((c) => normalizar(c.nombre) === normalizar(planilla.competencia));
  const competencia = mismoNombre.find((c) => String(c.anio) === planilla.anio) ?? mismoNombre[0] ?? competencias[0];
  const categoria = categorias.find((c) => normalizar(c.nombre) === normalizar(planilla.categoria)) ?? categorias[0];
  return { idCompetencia: competencia.idCompetencia, idCategoria: categoria.idCategoria };
}

/** Compara el titulo del archivo con el destino elegido. Es solo un aviso. */
export function diferenciasDeDestino(planilla: Planilla, competencia: Competencia, categoria: Categoria): string[] {
  return [
    ["competencia", planilla.competencia, competencia.nombre],
    ["año", planilla.anio, String(competencia.anio)],
    ["categoría", planilla.categoria, categoria.nombre],
  ]
    .filter(([, delArchivo, elegido]) => normalizar(delArchivo) !== normalizar(elegido))
    .map(([dato, delArchivo, elegido]) => `${dato}: el archivo dice «${delArchivo}» y elegiste «${elegido}»`);
}

/** Si recalcular TOTALES cambia los puntos, el resultado de antes y el de despues. */
export function cambioDeResultado({ local, visitante }: Planilla, diferencias: readonly Diferencia[]): string | null {
  const puntos = diferencias.filter((d) => d.columna === "puntos");
  if (puntos.length === 0) return null;
  const nuevo = (equipo: Planilla["local"]) =>
    puntos.find((d) => d.equipo === equipo.club)?.suma ?? equipo.totales.puntos;
  return (
    `Atención: cambia el resultado del partido. ${local.totales.puntos}-${visitante.totales.puntos} pasa a ` +
    `${nuevo(local)}-${nuevo(visitante)}.`
  );
}
