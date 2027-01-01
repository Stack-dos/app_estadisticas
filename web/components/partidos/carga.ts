import type { Periodos } from "@/components/partidos/puntos-por-cuarto";
import { PERIODOS_VACIOS } from "@/components/partidos/puntos-por-cuarto";
import {
  celdasDe,
  type Edicion,
  EDICION_VACIA,
  edicionDe,
  type EdicionTotales,
  type Fila,
  jugo,
} from "@/components/planilla-boxscore/modelo";
import type { Club } from "@/lib/api/clubes";
import type { Jugador } from "@/lib/api/jugadores";
import type { CargaPartido, PartidoCompleto, PartidoResumen } from "@/lib/api/partidos";
import type { Categoria, Competencia, Inscripcion } from "@/lib/api/torneos";
import { hoy, normalizar } from "@/lib/texto";

export const MAX_JUGADORES = 12;
const MIN_JUGADORES = 5;
const FILAS_A_MANO = 5;

type EdicionGuardada = Edicion & Pick<Fila, "guardada">;

/**
 * Todo lo que se escribio en el asistente. Vive en un solo lugar, arriba de los tres pasos: por eso "Atrás" no pierde
 * nada.
 *
 * Es solo lo que decidio el usuario. Lo que se puede calcular (los puntos, el marcador, las filas) no esta aca.
 */
export interface Borrador {
  idInscripcion: number | null;
  fecha: string;
  estadio: string;
  /** El nombre, elegido de la lista o escrito. Si no existe, el club se crea al guardar. */
  rival: string;
  deLocal: boolean;
  /** `null`: nadie toco las casillas, y vale lo que se propone segun la lista. */
  convocados: number[] | null;
  /** Lo escrito en cada fila, por su clave. Solo las que se tocaron. */
  propias: Record<string, EdicionGuardada>;
  rivales: Record<string, EdicionGuardada>;
  /** Cuantas filas a mano se agregaron para el rival. */
  agregadas: number;
  modoRival: "totales" | "boxscore";
  totales: EdicionTotales;
  /** `[tu equipo, el rival]`: asi, cambiar de local a visitante no mezcla los puntos. */
  periodos: Periodos;
}

const claveJugador = (idJugador: number) => `j${idJugador}`;
const claveNueva = (numero: number) => `n${numero}`;

export function borradorNuevo(inscripciones: readonly Inscripcion[]): Borrador {
  return {
    idInscripcion: inscripciones.length === 1 ? inscripciones[0].idInscripcion : null,
    fecha: hoy(),
    estadio: "",
    rival: "",
    deLocal: true,
    convocados: null,
    propias: {},
    rivales: {},
    agregadas: 0,
    modoRival: "totales",
    totales: { celdas: {}, puntos: "" },
    periodos: PERIODOS_VACIOS,
  };
}

/** El borrador de un partido ya cargado, o por que no se puede editar. */
export function borradorDe(
  { partido, boxscore, totales }: PartidoCompleto,
  club: Club,
  inscripciones: readonly Inscripcion[],
  clubes: readonly Club[],
): Borrador | string {
  const deLocal = partido.idClubLocal === club.idClub;
  if (!deLocal && partido.idClubVisitante !== club.idClub) return "Ese partido no es de tu club.";
  const inscripcion = inscripciones.find(
    (i) => i.idCompetencia === partido.idCompetencia && i.idCategoria === partido.idCategoria,
  );
  if (!inscripcion) return "Tu club ya no está inscripto en el torneo de este partido.";

  const idRival = deLocal ? partido.idClubVisitante : partido.idClubLocal;
  const filasDe = (idClub: number) => boxscore.filter((fila) => fila.idClub === idClub);
  const ediciones = (idClub: number) =>
    Object.fromEntries(filasDe(idClub).map((fila) => [claveJugador(fila.idJugador), edicionDe(fila)]));
  const totalesRival = totales.find((fila) => fila.idClub === idRival && fila.origen === "totales");
  const cuartos = partido.cuartos ?? [];
  const puntos = (idClub: number, nro: number) =>
    String(cuartos.find((c) => c.idClub === idClub && c.nroCuarto === nro)?.puntos ?? "");
  const periodos = Math.max(PERIODOS_VACIOS.length, ...cuartos.map((c) => c.nroCuarto));

  return {
    ...borradorNuevo([]),
    idInscripcion: inscripcion.idInscripcion,
    fecha: partido.fecha,
    estadio: partido.estadio ?? "",
    rival: clubes.find((c) => c.idClub === idRival)?.nombre ?? "",
    deLocal,
    convocados: filasDe(club.idClub).map((fila) => fila.idJugador),
    propias: ediciones(club.idClub),
    rivales: ediciones(idRival),
    modoRival: totalesRival ? "totales" : "boxscore",
    totales: totalesRival
      ? { celdas: celdasDe(totalesRival), puntos: String(totalesRival.puntos) }
      : { celdas: {}, puntos: "" },
    periodos: Array.from(
      { length: periodos },
      (_, i) => [puntos(club.idClub, i + 1), puntos(idRival, i + 1)] as const,
    ),
  };
}

/** Los convocados que valen: los elegidos que siguen en la lista. Con 12 o menos, lo normal es que vayan todos. */
export function convocadosDe({ convocados }: Borrador, lista: readonly Jugador[]): number[] {
  const ids = lista.map((jugador) => jugador.id);
  if (convocados) return ids.filter((id) => convocados.includes(id));
  return ids.length <= MAX_JUGADORES ? ids : [];
}

const filaDe = (jugador: Jugador, ediciones: Record<string, EdicionGuardada>): Fila => {
  const clave = claveJugador(jugador.id);
  return { ...EDICION_VACIA, ...ediciones[clave], clave, idJugador: jugador.id, titulo: jugador.nombre_completo };
};

export function filasPropias(borrador: Borrador, lista: readonly Jugador[]): Fila[] {
  const convocados = convocadosDe(borrador, lista);
  return lista.filter((jugador) => convocados.includes(jugador.id)).map((jugador) => filaDe(jugador, borrador.propias));
}

/** Los jugadores de la lista del rival, si tiene, y las filas para escribir a mano. */
export function filasRivales({ rivales, agregadas }: Borrador, lista: readonly Jugador[]): Fila[] {
  const visibles = (lista.length ? 0 : FILAS_A_MANO) + agregadas;
  // Una fila escrita no se esconde aunque el rival nuevo ya tenga lista
  const numeros = Object.keys(rivales).flatMap((clave) => (clave.startsWith("n") ? Number(clave.slice(1)) : []));
  const ultima = Math.max(visibles, ...numeros.map((numero) => numero + 1));
  const aMano = Array.from({ length: ultima }, (_, numero): Fila => {
    const clave = claveNueva(numero);
    const edicion = { ...EDICION_VACIA, ...rivales[clave] };
    const nombre = `${edicion.nombre} ${edicion.apellido}`.trim();
    return { ...edicion, clave, idJugador: null, titulo: nombre || `Rival ${numero + 1}` };
  });
  return [...lista.map((jugador) => filaDe(jugador, rivales)), ...aMano];
}

/** Los que tenian estadisticas y ya no estan en la lista: al guardar se pierden. */
export const faltantes = (guardadas: readonly { idJugador: number; nombreJugador: string }[], lista: readonly Jugador[]) =>
  guardadas.filter((fila) => !lista.some((jugador) => jugador.id === fila.idJugador)).map((f) => f.nombreJugador);

/** Que falta en el primer paso, o `null` si se puede seguir. */
export function errorDeDatos(borrador: Borrador, club: Club, lista: readonly Jugador[]): string | null {
  if (borrador.idInscripcion === null) return "Elegí la competencia y categoría del partido.";
  if (!borrador.fecha) return "Indicá la fecha del partido.";
  if (lista.length === 0) return "Tu planilla está vacía: revisá la lista de buena fe de este torneo.";
  if (!borrador.rival.trim()) return "Elegí el rival o escribí su nombre.";
  if (normalizar(borrador.rival) === normalizar(club.nombre)) return "El rival no puede ser tu propio club.";
  return null;
}

/** Cosas raras pero posibles: se avisan y se puede guardar igual. */
export function avisosDe(
  carga: CargaPartido,
  rival: string,
  filas: readonly Fila[],
  partidos: readonly PartidoResumen[],
  torneo: { competencia?: Competencia; categoria?: Categoria },
  idPartido: number | null,
): string[] {
  const avisos: string[] = [];
  const cantidad = filas.filter(jugo).length;
  if (cantidad < MIN_JUGADORES) {
    avisos.push(
      `Cargaste ${cantidad} ${cantidad === 1 ? "jugador" : "jugadores"} de tu equipo, y un partido arranca con al ` +
        `menos ${MIN_JUGADORES}. Si alguno jugó y quedó con la fila vacía, no se guarda.`,
    );
  }
  const { competencia, categoria } = torneo;
  const repetido = partidos.some(
    (p) =>
      p.idPartido !== idPartido &&
      p.fecha === carga.partido.fecha &&
      p.competencia === competencia?.nombre &&
      p.anioCompetencia === competencia.anio &&
      p.categoria === categoria?.nombre &&
      [p.clubLocal, p.clubVisitante].some((nombre) => normalizar(nombre) === normalizar(rival)),
  );
  if (repetido) avisos.push(`Ya cargaste un partido contra ${rival} el ${carga.partido.fecha} en este torneo.`);
  return avisos;
}
