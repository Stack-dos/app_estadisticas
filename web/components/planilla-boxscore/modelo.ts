import type { Estadistica, FilaBoxscore, FilaTotales, Totales } from "@/lib/api/partidos";
import { leerMinutos, textoMinutos } from "@/lib/minutos";

/*
 * Las reglas de la planilla, sin nada de pantalla: que columnas hay, cuanto suma cada fila y que esta mal.
 *
 * Las celdas guardan TEXTO, que es lo que se escribe ("", "3", "12:30"). Recien al armar el pedido pasan a numeros.
 */

/** Las columnas, en el orden de la planilla de Excel del club. */
export const COLUMNAS = [
  { campo: "minutosJugados", sigla: "Min", nombre: "Minutos jugados (25 o 12:30)" },
  { campo: "t2c", sigla: "T2C", nombre: "Dobles convertidos" },
  { campo: "t2l", sigla: "T2L", nombre: "Dobles lanzados" },
  { campo: "t3c", sigla: "T3C", nombre: "Triples convertidos" },
  { campo: "t3l", sigla: "T3L", nombre: "Triples lanzados" },
  { campo: "t1c", sigla: "T1C", nombre: "Libres convertidos" },
  { campo: "t1l", sigla: "T1L", nombre: "Libres lanzados" },
  { campo: "rebotesDef", sigla: "RD", nombre: "Rebotes defensivos" },
  { campo: "rebotesOf", sigla: "RO", nombre: "Rebotes ofensivos" },
  { campo: "asistencias", sigla: "AST", nombre: "Asistencias" },
  { campo: "recuperos", sigla: "REC", nombre: "Recuperos" },
  { campo: "perdidas", sigla: "PER", nombre: "Pérdidas" },
  { campo: "taponesRealizados", sigla: "TAP+", nombre: "Tapones realizados" },
  { campo: "taponesRecibidos", sigla: "TAP-", nombre: "Tapones recibidos" },
  { campo: "faltasRecibidas", sigla: "FR", nombre: "Faltas recibidas" },
  { campo: "faltasCometidas", sigla: "FC", nombre: "Faltas cometidas" },
] as const;

export type Campo = (typeof COLUMNAS)[number]["campo"];
export type Celdas = Partial<Record<Campo, string>>;
type Numeros = Record<Campo, number>;

/** Donde empieza un grupo: cada par de tiros y lo que viene despues. Ahi va una linea, para no confundir los pares. */
const INICIOS: readonly Campo[] = ["t2c", "t3c", "t1c", "rebotesDef"];
export const separador = (campo: Campo) => INICIOS.includes(campo) && "border-l border-l-foreground/25";

/** Los totales de un equipo no llevan minutos. */
export const COLUMNAS_TOTALES = COLUMNAS.filter(({ campo }) => campo !== "minutosJugados");

const TIROS = [
  ["t2c", "t2l"],
  ["t3c", "t3l"],
  ["t1c", "t1l"],
] as const;
const MAX_MINUTOS = 50; // el mismo tope que `MAX_MINUTOS_JUGADOR` en el dominio

/** Lo que se escribio en la fila de un jugador. */
export interface Edicion {
  celdas: Celdas;
  dorsal: string;
  titular: boolean;
  /** Solo en las filas escritas a mano. */
  nombre: string;
  apellido: string;
}

/** Lo que ya estaba guardado de un jugador, al editar un partido. */
interface Guardada {
  dorsal: string | null;
  titular: boolean | null;
  /** Estaba en la planilla sin haber jugado: con la fila en cero se vuelve a guardar igual. */
  enCero: boolean;
}

export interface Fila extends Edicion {
  clave: string;
  /** `null` en las filas del rival escritas a mano. */
  idJugador: number | null;
  /** Como se la nombra en pantalla. */
  titulo: string;
  guardada?: Guardada;
}

export const EDICION_VACIA: Edicion = { celdas: {}, dorsal: "", titular: false, nombre: "", apellido: "" };

export interface ErrorCelda {
  clave: string;
  campo: Campo | "dorsal" | "nombre" | "apellido" | "puntos";
  mensaje: string;
}

/** Un entero sin signo. Vacio es 0, y `null` es que no se entiende. */
export function leerEntero(texto: string): number | null {
  const limpio = texto.trim();
  if (!limpio) return 0;
  return /^\d+$/.test(limpio) ? Number(limpio) : null;
}

function leerCelda(campo: Campo, texto = ""): number | null {
  return campo === "minutosJugados" && texto.trim() ? leerMinutos(texto.trim()) : leerEntero(texto);
}

/** Los numeros de una fila. Lo que no se entiende cuenta como 0: para avisar esta `erroresDeCeldas`. */
export function numeros(celdas: Celdas): Numeros {
  return Object.fromEntries(COLUMNAS.map(({ campo }) => [campo, leerCelda(campo, celdas[campo]) ?? 0])) as Numeros;
}

/** Los puntos no se escriben: salen de los tiros. */
export const puntosDe = ({ t2c, t3c, t1c }: Numeros) => t2c * 2 + t3c * 3 + t1c;

export const hayTiros = (celdas: Celdas) => {
  const valores = numeros(celdas);
  return TIROS.some(([convertidos, lanzados]) => valores[convertidos] > 0 || valores[lanzados] > 0);
};

/** La fila "Equipo": la suma de cada columna. */
export function sumar(filas: readonly Fila[]): Numeros {
  const total = numeros({});
  for (const fila of filas) {
    const valores = numeros(fila.celdas);
    for (const { campo } of COLUMNAS) total[campo] += valores[campo];
  }
  return total;
}

/** Si el jugador va al partido. Una fila vacia es alguien que no jugo. */
export const jugo = (fila: Fila) =>
  fila.titular || Boolean(fila.guardada?.enCero) || Object.values(numeros(fila.celdas)).some((valor) => valor > 0);

const SIGLAS = Object.fromEntries(COLUMNAS.map(({ campo, sigla }) => [campo, sigla])) as Record<Campo, string>;

/** Las reglas del dominio que se pueden señalar en una celda. Python las vuelve a revisar al guardar. */
function erroresDeCeldas(clave: string, celdas: Celdas): ErrorCelda[] {
  const errores: ErrorCelda[] = [];
  for (const { campo, sigla } of COLUMNAS) {
    const valor = leerCelda(campo, celdas[campo]);
    if (valor === null) {
      const forma = campo === "minutosJugados" ? "van como 25 o 12:30" : "tiene que ser un número entero, sin signo";
      errores.push({ clave, campo, mensaje: `${sigla} ${forma}` });
    } else if (campo === "minutosJugados" && valor > MAX_MINUTOS) {
      errores.push({ clave, campo, mensaje: `${sigla} no puede pasar de ${MAX_MINUTOS}` });
    }
  }
  const valores = numeros(celdas);
  for (const [convertidos, lanzados] of TIROS) {
    // Si los lanzados no se entienden, ese es el error: comparar contra 0 daria otro que confunde
    if (leerCelda(lanzados, celdas[lanzados]) !== null && valores[convertidos] > valores[lanzados]) {
      const [c, l] = [SIGLAS[convertidos], SIGLAS[lanzados]];
      errores.push({ clave, campo: convertidos, mensaje: `${c} (${valores[convertidos]}) es mayor que ${l} (${valores[lanzados]})` });
    }
  }
  return errores;
}

/** Todo lo que esta mal en una planilla, celda por celda. */
export function erroresDeFilas(filas: readonly Fila[]): ErrorCelda[] {
  return filas.flatMap((fila) => {
    const { clave } = fila;
    const errores = erroresDeCeldas(clave, fila.celdas);
    const dorsal = fila.dorsal.trim();
    if (dorsal && !/^\d+$/.test(dorsal)) {
      errores.push({ clave, campo: "dorsal", mensaje: "el dorsal tiene que ser un número" });
    } else if (!dorsal && fila.guardada?.dorsal) {
      // Para la API vacio es "deja el que estaba": sin este aviso el dorsal borrado volveria a aparecer
      errores.push({ clave, campo: "dorsal", mensaje: `el dorsal se puede cambiar, pero no borrar (era ${fila.guardada.dorsal})` });
    }
    if (fila.idJugador === null && (jugo(fila) || errores.length > 0 || fila.nombre.trim() || fila.apellido.trim())) {
      if (!fila.nombre.trim()) errores.push({ clave, campo: "nombre", mensaje: "falta el nombre" });
      if (!fila.apellido.trim()) errores.push({ clave, campo: "apellido", mensaje: "falta el apellido" });
      if (errores.length === 0 && !jugo(fila)) {
        errores.push({ clave, campo: "minutosJugados", mensaje: "no tiene estadísticas: cargalas o borrá el nombre" });
      }
    }
    return errores;
  });
}

/** Los jugadores que van en el pedido. Se llama con la planilla sin errores. */
export function estadisticas(filas: readonly Fila[]): Estadistica[] {
  // Con un titular marcado, los demas son suplentes. Sin ninguno no se sabe, y no se inventa
  const seSabe = filas.some((fila) => fila.titular);
  return filas.filter(jugo).map((fila) => {
    const valores = numeros(fila.celdas);
    return {
      idJugador: fila.idJugador,
      nombre: fila.nombre.trim(),
      apellido: fila.apellido.trim(),
      ...valores,
      puntos: puntosDe(valores),
      dorsal: fila.dorsal.trim() || null,
      titular: seSabe || (fila.guardada?.titular ?? null) !== null ? fila.titular : null,
    };
  });
}

/** La fila de totales de un equipo: los puntos se escriben solo si no hay tiros. */
export interface EdicionTotales {
  celdas: Celdas;
  puntos: string;
}

export const CLAVE_TOTALES = "totales";

export const puntosDeTotales = ({ celdas, puntos }: EdicionTotales) =>
  hayTiros(celdas) ? puntosDe(numeros(celdas)) : (leerEntero(puntos) ?? 0);

export function erroresDeTotales({ celdas, puntos }: EdicionTotales): ErrorCelda[] {
  const errores = erroresDeCeldas(CLAVE_TOTALES, celdas);
  if (!hayTiros(celdas)) {
    if (!puntos.trim()) errores.push({ clave: CLAVE_TOTALES, campo: "puntos", mensaje: "cargá al menos los puntos" });
    else if (leerEntero(puntos) === null)
      errores.push({ clave: CLAVE_TOTALES, campo: "puntos", mensaje: "PTS tiene que ser un número entero, sin signo" });
  }
  return errores;
}

export function totalesDe(edicion: EdicionTotales, idClub: number): Totales {
  const valores: Partial<Numeros> = numeros(edicion.celdas);
  delete valores.minutosJugados;
  return { ...(valores as Omit<Numeros, "minutosJugados">), idClub, puntos: puntosDeTotales(edicion) };
}

/** Lo guardado como texto de celda. Los ceros quedan vacios, igual que al cargar. */
export function celdasDe(guardado: FilaBoxscore | FilaTotales): Celdas {
  const celdas: Celdas = {};
  for (const { campo } of COLUMNAS) {
    const valor = campo in guardado ? (guardado as FilaBoxscore)[campo] : 0;
    if (valor) celdas[campo] = campo === "minutosJugados" ? textoMinutos(valor) : String(valor);
  }
  return celdas;
}

/** La fila de un jugador ya cargado, lista para editar. */
export function edicionDe(guardado: FilaBoxscore): Edicion & { guardada: Guardada } {
  const celdas = celdasDe(guardado);
  const [dorsal, titular] = [guardado.dorsal ?? null, guardado.titular ?? null];
  return {
    ...EDICION_VACIA,
    celdas,
    dorsal: dorsal ?? "",
    titular: titular ?? false,
    guardada: { dorsal, titular, enCero: Object.keys(celdas).length === 0 },
  };
}
