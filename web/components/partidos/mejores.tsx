import { NombreJugador } from "@/components/jugadores/nombre-jugador";
import { EscudoClub } from "@/components/escudo-club";
import type { FilaBoxscore } from "@/lib/api/partidos";

const RUBROS: [string, (fila: FilaBoxscore) => number | null | undefined][] = [
  ["Más puntos", (f) => f.puntos],
  ["Más rebotes", (f) => f.rebotesTotales],
  ["Más asistencias", (f) => f.asistencias],
  // La trae la planilla de la federacion: un partido cargado a mano no la tiene
  ["Mejor valoración", (f) => f.valoracion],
];

/** El mejor del partido en cada rubro, de cualquiera de los dos equipos. El rubro sin datos no aparece. */
export function MejoresDelPartido({ filas, propio }: { filas: readonly FilaBoxscore[]; propio: number }) {
  const tarjetas = RUBROS.flatMap(([rubro, valor]) => {
    const conDato = filas.filter((fila) => valor(fila) != null);
    const maximo = Math.max(...conDato.map((fila) => valor(fila)!));
    if (conDato.length === 0 || maximo === 0) return []; // nadie sumo: no hay un mejor
    return [{ rubro, maximo, mejores: conDato.filter((fila) => valor(fila) === maximo) }];
  });
  if (tarjetas.length === 0) return null;
  return (
    <ul aria-label="Los mejores del partido" className="grid gap-4 sm:grid-cols-2 xl:auto-cols-fr xl:grid-flow-col xl:grid-cols-none">
      {tarjetas.map(({ rubro, maximo, mejores: [mejor, ...empatados] }) => (
        <li key={rubro} className="flex items-center gap-4 rounded-xl bg-card px-5 py-4">
          <EscudoClub nombre={mejor.nombreClub} rival={mejor.idClub !== propio} className="h-11" />
          <div className="min-w-0 flex-1">
            <p className="text-sm text-muted-foreground">
              {rubro}
              <span className="sr-only">, de {mejor.nombreClub}</span>
            </p>
            <p className="leading-tight">
              <NombreJugador id={mejor.idJugador} nombre={mejor.nombreJugador} />
              {empatados.length > 0 && <span className="text-sm text-muted-foreground"> y {empatados.length} más</span>}
            </p>
          </div>
          <p className="cifra text-5xl">{maximo}</p>
        </li>
      ))}
    </ul>
  );
}
