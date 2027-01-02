import { NombreJugador } from "@/components/jugadores/nombre-jugador";
import { NombreClub } from "@/components/partidos/nombre-club";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import type { FilaBoxscore, FilaTotales } from "@/lib/api/partidos";
import { textoMinutos } from "@/lib/minutos";

/** Lo que tienen en comun la fila de un jugador, la de un equipo y la de una planilla importada. */
export const ESTADISTICAS: Columna<Omit<FilaTotales, "idClub" | "nombreClub" | "origen">>[] = [
  { titulo: "PTS", celda: (f) => <span className="font-extrabold">{f.puntos}</span>, numerica: true },
  { titulo: "T2", celda: (f) => `${f.t2c}/${f.t2l}`, numerica: true },
  { titulo: "T3", celda: (f) => `${f.t3c}/${f.t3l}`, numerica: true },
  { titulo: "T1", celda: (f) => `${f.t1c}/${f.t1l}`, numerica: true },
  { titulo: "RD", celda: (f) => f.rebotesDef, numerica: true },
  { titulo: "RO", celda: (f) => f.rebotesOf, numerica: true },
  { titulo: "REB", celda: (f) => f.rebotesDef + f.rebotesOf, numerica: true },
  { titulo: "AST", celda: (f) => f.asistencias, numerica: true },
  { titulo: "REC", celda: (f) => f.recuperos, numerica: true },
  { titulo: "PER", celda: (f) => f.perdidas, numerica: true },
  { titulo: "TAP+", celda: (f) => f.taponesRealizados, numerica: true },
  { titulo: "TAP-", celda: (f) => f.taponesRecibidos, numerica: true },
  { titulo: "FR", celda: (f) => f.faltasRecibidas, numerica: true },
  { titulo: "FC", celda: (f) => f.faltasCometidas, numerica: true },
];

const ORIGENES: Record<string, string> = { boxscore: "Suma del boxscore", totales: "Totales cargados" };

/** `idPropio` es el club activo, el que va en naranja. */
export function TablaTotales({ filas, idPropio }: { filas: readonly FilaTotales[]; idPropio: number }) {
  const columnas: Columna<FilaTotales>[] = [
    { titulo: "Equipo", celda: (f) => <NombreClub nombre={f.nombreClub} propio={f.idClub === idPropio} /> },
    { titulo: "Origen", celda: (f) => ORIGENES[f.origen] ?? f.origen },
    ...ESTADISTICAS,
  ];
  return (
    <TablaDatos
      nombre="Totales por equipo"
      columnas={columnas}
      filas={filas}
      clave={(fila) => fila.idClub}
      vacio={{ mensaje: "Este partido todavía no tiene estadísticas cargadas." }}
    />
  );
}

/** El boxscore de un equipo. El dorsal, los titulares y la valoracion se ven solo si estan cargados: son opcionales. */
export function TablaBoxscore({ equipo, filas }: { equipo: string; filas: readonly FilaBoxscore[] }) {
  const columnas: Columna<FilaBoxscore>[] = [
    {
      titulo: "Jugador",
      celda: (f) => (
        <>
          <NombreJugador id={f.idJugador} nombre={f.nombreJugador} />
          {f.titular && <span className="text-sm text-muted-foreground"> · titular</span>}
        </>
      ),
    },
    { titulo: "Min", celda: (f) => textoMinutos(f.minutosJugados), numerica: true },
    ...ESTADISTICAS,
  ];
  if (filas.some((f) => f.valoracion != null)) {
    columnas.push({ titulo: "VAL", celda: (f) => f.valoracion ?? "—", numerica: true });
  }
  if (filas.some((f) => f.dorsal != null)) {
    columnas.unshift({ titulo: "N.º", celda: (f) => f.dorsal ?? "—", numerica: true });
  }
  return (
    <TablaDatos
      nombre={`Boxscore de ${equipo}`}
      columnas={columnas}
      filas={filas}
      clave={(fila) => fila.idJugador}
      vacio={{ mensaje: "Sin jugadores cargados." }}
    />
  );
}
