import { ArrowRight } from "lucide-react";
import Link from "next/link";

import { EscudoClub } from "@/components/escudo-club";
import { Resultado } from "@/components/partidos/marcador";
import type { PartidoResumen } from "@/lib/api/partidos";
import { cn } from "@/lib/utils";

interface Props {
  /** En el orden en que se muestran: los del mismo mes, seguidos. */
  partidos: readonly PartidoResumen[];
  /** El club activo: naranja, como en toda la app. */
  propio: string;
  /** Desde que club se mira "Victoria" o "Derrota". Sin el (todos los clubes) no se dice. */
  elegido?: string;
}

// Con la hora, la fecha es la de esta PC. "2026-05-01" solo es medianoche en Londres: aca daria el dia anterior
const textoFecha = (fecha: string, formato: Intl.DateTimeFormatOptions) =>
  new Date(`${fecha}T00:00`).toLocaleDateString("es-AR", formato);

/** Los partidos como renglones de un tablero, agrupados por mes. El renglon entero abre el detalle. */
export function ListaPartidos({ partidos, propio, elegido }: Props) {
  const meses = [...new Set(partidos.map((partido) => partido.fecha.slice(0, 7)))];
  return meses.map((mes) => (
    <section key={mes} className="space-y-3">
      <h2 className="text-xl font-extrabold first-letter:uppercase">
        {textoFecha(`${mes}-01`, { month: "long", year: "numeric" })}
      </h2>
      <ul className="space-y-2">
        {partidos
          .filter((partido) => partido.fecha.startsWith(mes))
          .map((partido) => (
            <li key={partido.idPartido}>
              <Renglon partido={partido} propio={propio} elegido={elegido} />
            </li>
          ))}
      </ul>
    </section>
  ));
}

function Renglon({ partido, propio, elegido }: Omit<Props, "partidos"> & { partido: PartidoResumen }) {
  const color = (nombre: string) => nombre === propio && "text-marca-texto";
  const equipo = (nombre: string, local: boolean) => (
    <span className={cn("flex min-w-0 items-center gap-3", local && "flex-row-reverse text-right")}>
      <EscudoClub nombre={nombre} rival={nombre !== propio} className="h-10" />
      <span className={cn("min-w-0 font-bold text-balance", color(nombre))}>{nombre}</span>
    </span>
  );
  return (
    <Link
      href={`/partidos/ver?id=${partido.idPartido}`}
      className="group/renglon grid grid-cols-[1fr_auto_1fr] items-center gap-x-4 gap-y-3 rounded-xl bg-card px-5 py-3 transition-colors outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring md:grid-cols-[11rem_1fr_auto_1fr_6rem_auto] lg:grid-cols-[13rem_1fr_auto_1fr_6rem_auto]"
    >
      <span className="max-md:col-span-full">
        <span className="block font-semibold">
          {textoFecha(partido.fecha, { weekday: "short", day: "numeric", month: "short" })}
        </span>{" "}
        <span className="block text-sm text-muted-foreground">
          {partido.competencia} {partido.anioCompetencia}
          {partido.categoria && ` · ${partido.categoria}`}
        </span>
      </span>{" "}
      {equipo(partido.clubLocal, true)}{" "}
      {/* Ancho fijo, con lugar para tres cifras por lado: asi los escudos quedan en la misma linea en todos los renglones */}
      <span className="cifra grid w-34 grid-cols-[1fr_auto_1fr] gap-x-2 text-4xl">
        <span className={cn("text-right", color(partido.clubLocal))}>{partido.puntosLocal ?? "—"}</span>{" "}
        <span className="text-muted-foreground">-</span>{" "}
        <span className={cn(color(partido.clubVisitante))}>{partido.puntosVisitante ?? "—"}</span>
      </span>{" "}
      {equipo(partido.clubVisitante, false)}{" "}
      <span className="max-md:col-span-full max-md:justify-self-center md:text-right">
        {elegido && <Resultado partido={partido} club={elegido} />}
      </span>
      <ArrowRight
        aria-hidden
        className="size-5 text-muted-foreground transition-transform group-hover/renglon:translate-x-1 max-md:hidden"
      />
    </Link>
  );
}
