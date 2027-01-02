import { NombreJugador } from "@/components/jugadores/nombre-jugador";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import type { Lider } from "@/lib/api/partidos";
import { decimal } from "@/lib/texto";

/** Cuantos entran en cada tabla. */
const FILAS = 5;
/** Con menos partidos, el promedio es de un buen dia y no del jugador. */
const MIN_PARTIDOS = 3;

const promedio = (titulo: string, total: (lider: Lider) => number): Columna<Lider> => ({
  titulo,
  celda: (lider) => decimal(total(lider) / lider.partidosJugados),
  numerica: true,
});
export const rebotes = (lider: Lider) => lider.rebotesOf + lider.rebotesDef;
const PARTIDOS: Columna<Lider> = { titulo: "PJ", celda: (lider) => lider.partidosJugados, numerica: true };

/** El nombre con su puesto adelante. Si es largo baja de renglon: cortado o de corrido taparia los numeros. */
const jugador = (filas: readonly Lider[]): Columna<Lider> => ({
  titulo: "Jugador",
  celda: (lider) => (
    <span className="flex items-center gap-3 leading-tight font-bold whitespace-normal transition-colors group-hover/fila:text-marca-texto">
      <span
        aria-hidden
        className="cifra grid size-9 shrink-0 place-items-center rounded-lg bg-muted text-xl text-foreground transition group-hover/fila:scale-108 group-hover/fila:bg-marca group-hover/fila:text-marca-foreground"
      >
        {filas.indexOf(lider) + 1}
      </span>
      <NombreJugador id={lider.idJugador} nombre={lider.nombreJugador} />
    </span>
  ),
});

/** Los que jugaron lo suficiente como para comparar sus promedios. */
function conMinimo(lideres: readonly Lider[]) {
  // Si todavia nadie llega al minimo, alcanza con lo que jugo el que mas: la tabla no arranca vacia
  const minimo = Math.min(MIN_PARTIDOS, Math.max(...lideres.map((lider) => lider.partidosJugados)));
  return lideres.filter((lider) => lider.partidosJugados >= minimo);
}

/** En que puesto del equipo esta un jugador segun su promedio. Sin el minimo de partidos no tiene. */
export function puestoDe(idJugador: number, lideres: readonly Lider[], total: (lider: Lider) => number): number | null {
  const comparables = conMinimo(lideres);
  const suyo = comparables.find((lider) => lider.idJugador === idJugador);
  if (!suyo) return null;
  const porPartido = (lider: Lider) => total(lider) / lider.partidosJugados;
  return 1 + comparables.filter((lider) => porPartido(lider) > porPartido(suyo)).length; // con empate, el mismo puesto
}

/** Los que mas puntos promedian. `lideres` ya viene en ese orden. */
export function TablaPromedios({ lideres }: { lideres: readonly Lider[] }) {
  const filas = conMinimo(lideres).slice(0, FILAS);
  const puntos = promedio("PTS", (l) => l.puntos);
  return (
    <TablaDatos
      nombre="Promedios por partido"
      columnas={[
        jugador(filas),
        PARTIDOS,
        { ...puntos, celda: (lider) => <b>{puntos.celda(lider)}</b> },
        promedio("REB", rebotes),
        promedio("AST", (l) => l.asistencias),
        promedio("FC", (l) => l.faltasCometidas),
      ]}
      filas={filas}
      clave={(lider) => lider.idJugador}
      vacio={{ mensaje: "Los promedios aparecen cuando un partido tenga el boxscore de tu equipo." }}
    />
  );
}

interface Ranking {
  titulo: string;
  /** Por lo que se ordena. El que tiene cero no entra. */
  valor: (lider: Lider) => number;
  /** Con el mismo valor, va primero el que menos tiene de esto. */
  desempate: (lider: Lider) => number;
  columnas: Columna<Lider>[];
}

/** Ordena por convertidos y no por porcentaje: si no, ganaria el que tiro una sola vez y la metio. */
const tiro = (titulo: string, sigla: string, convertidos: (l: Lider) => number, lanzados: (l: Lider) => number): Ranking => ({
  titulo,
  valor: convertidos,
  desempate: lanzados,
  columnas: [
    { titulo: `${sigla}C`, celda: (l) => <b>{convertidos(l)}</b>, numerica: true },
    { titulo: `${sigla}L`, celda: lanzados, numerica: true },
    { titulo: "%", celda: (l) => `${Math.round((convertidos(l) / lanzados(l)) * 100)}%`, numerica: true },
  ],
});

const RANKINGS: Ranking[] = [
  {
    titulo: "Goleadores",
    valor: (l) => l.puntos,
    desempate: (l) => l.partidosJugados,
    columnas: [PARTIDOS, { titulo: "PTS", celda: (l) => <b>{l.puntos}</b>, numerica: true }],
  },
  {
    titulo: "Rebotes",
    valor: rebotes,
    desempate: (l) => l.partidosJugados,
    columnas: [
      { titulo: "OF", celda: (l) => l.rebotesOf, numerica: true },
      { titulo: "DEF", celda: (l) => l.rebotesDef, numerica: true },
      { titulo: "REB", celda: (l) => <b>{rebotes(l)}</b>, numerica: true },
    ],
  },
  tiro("Dobles", "T2", (l) => l.t2c, (l) => l.t2l),
  tiro("Triples", "T3", (l) => l.t3c, (l) => l.t3l),
  tiro("Libres", "T1", (l) => l.t1c, (l) => l.t1l),
];

/** Los cinco primeros de cada rubro, sumando todos los partidos. Arriba puntos y rebotes, abajo los tres tiros. */
export function TablasTotales({ lideres }: { lideres: readonly Lider[] }) {
  return (
    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-6">
      {RANKINGS.map(({ titulo, valor, desempate, columnas }, i) => {
        const filas = lideres
          .filter((lider) => valor(lider) > 0)
          .sort((a, b) => valor(b) - valor(a) || desempate(a) - desempate(b))
          .slice(0, FILAS);
        return (
          <section key={titulo} className={i < 2 ? "min-w-0 space-y-2 xl:col-span-3" : "min-w-0 space-y-2 xl:col-span-2"}>
            <h3 className="font-bold">{titulo}</h3>
            <TablaDatos
              nombre={titulo}
              columnas={[jugador(filas), ...columnas]}
              filas={filas}
              clave={(lider) => lider.idJugador}
              vacio={{ mensaje: "Todavía nadie sumó en este rubro." }}
            />
          </section>
        );
      })}
    </div>
  );
}
