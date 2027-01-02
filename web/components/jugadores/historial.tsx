import Link from "next/link";

import { NombreClub } from "@/components/partidos/nombre-club";
import { Resultado } from "@/components/partidos/marcador";
import { ESTADISTICAS } from "@/components/partidos/tablas-estadisticas";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import type { FilaBoxscore, PartidoResumen } from "@/lib/api/partidos";
import { textoMinutos } from "@/lib/minutos";
import { textoFecha } from "@/lib/texto";

/** Un partido de un jugador: el partido, lo que hizo y contra quien. */
export interface PartidoJugado {
  partido: PartidoResumen;
  fila: FilaBoxscore;
  rival: string;
}

/** Los partidos del jugador, del mas nuevo al mas viejo. `propio` es el club activo, el que va en naranja. */
export function Historial({ partidos, propio }: { partidos: readonly PartidoJugado[]; propio: string }) {
  const columnas: Columna<PartidoJugado>[] = [
    {
      titulo: "Fecha",
      celda: ({ partido }) => (
        <Link
          href={`/partidos/ver?id=${partido.idPartido}`}
          className="rounded-sm whitespace-nowrap underline underline-offset-4 outline-none focus-visible:ring-3 focus-visible:ring-ring"
        >
          {textoFecha(partido.fecha, { day: "2-digit", month: "2-digit", year: "2-digit" })}
        </Link>
      ),
    },
    { titulo: "Rival", celda: ({ rival }) => <NombreClub nombre={rival} propio={rival === propio} /> },
    { titulo: "Resultado", celda: ({ partido, fila }) => <Resultado partido={partido} club={fila.nombreClub} /> },
    { titulo: "Min", celda: ({ fila }) => textoMinutos(fila.minutosJugados), numerica: true },
    ...ESTADISTICAS.map((columna) => ({ ...columna, celda: ({ fila }: PartidoJugado) => columna.celda(fila) })),
  ];
  return (
    <TablaDatos
      nombre="Historial de partidos"
      columnas={columnas}
      filas={partidos.toReversed()}
      clave={({ partido }) => partido.idPartido}
      vacio={{ mensaje: "Todavía no tiene partidos con estadísticas." }}
    />
  );
}
