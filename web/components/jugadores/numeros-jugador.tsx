import { type Columna, TablaDatos } from "@/components/tabla-datos";
import type { FilaBoxscore } from "@/lib/api/partidos";
import { textoMinutos } from "@/lib/minutos";
import { decimal } from "@/lib/texto";

interface Props {
  /** Una por partido jugado. Nunca vacia: sin partidos no hay promedio. */
  filas: readonly FilaBoxscore[];
}

type Dato = (fila: FilaBoxscore) => number;
export const sumar = (filas: readonly FilaBoxscore[], dato: Dato) => filas.reduce((total, fila) => total + dato(fila), 0);

const ESTADISTICAS: [string, Dato][] = [
  ["PTS", (f) => f.puntos],
  ["T2C", (f) => f.t2c],
  ["T2L", (f) => f.t2l],
  ["T3C", (f) => f.t3c],
  ["T3L", (f) => f.t3l],
  ["T1C", (f) => f.t1c],
  ["T1L", (f) => f.t1l],
  ["RD", (f) => f.rebotesDef],
  ["RO", (f) => f.rebotesOf],
  ["REB", (f) => f.rebotesTotales],
  ["AST", (f) => f.asistencias],
  ["REC", (f) => f.recuperos],
  ["PER", (f) => f.perdidas],
  ["TAP+", (f) => f.taponesRealizados],
  ["TAP-", (f) => f.taponesRecibidos],
  ["FR", (f) => f.faltasRecibidas],
  ["FC", (f) => f.faltasCometidas],
];

/** Todas las estadisticas en dos filas: por partido y en total. */
export function TablaTotalesJugador({ filas }: Props) {
  const columnas: Columna<"Promedio" | "Total">[] = [
    { titulo: "", celda: (cual) => <b>{cual}</b> },
    {
      titulo: "Min",
      celda: (cual) => textoMinutos(sumar(filas, (f) => f.minutosJugados) / (cual === "Total" ? 1 : filas.length)),
      numerica: true,
    },
    ...ESTADISTICAS.map(([titulo, dato]) => ({
      titulo,
      celda: (cual: string) => (cual === "Total" ? sumar(filas, dato) : decimal(sumar(filas, dato) / filas.length)),
      numerica: true,
    })),
  ];
  return (
    <TablaDatos
      nombre="Promedios y totales"
      columnas={columnas}
      filas={["Promedio", "Total"]}
      clave={(cual) => cual}
      vacio={{ mensaje: "" }}
    />
  );
}
