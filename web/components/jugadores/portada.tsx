import Link from "next/link";
import type { ReactNode } from "react";

import { EscudoClub } from "@/components/escudo-club";
import { Estadio } from "@/components/estadio";
import { sumar } from "@/components/jugadores/numeros-jugador";
import { puestoDe, rebotes } from "@/components/partidos/lideres";
import { Button } from "@/components/ui/button";
import type { JugadorConClub } from "@/lib/api/jugadores";
import type { FilaBoxscore, Lider } from "@/lib/api/partidos";
import { decimal } from "@/lib/texto";
import { cn } from "@/lib/utils";

const PROMEDIOS: [string, (fila: FilaBoxscore) => number, (lider: Lider) => number][] = [
  ["Puntos", (f) => f.puntos, (l) => l.puntos],
  ["Rebotes", (f) => f.rebotesTotales, rebotes],
  ["Asistencias", (f) => f.asistencias, (l) => l.asistencias],
];

interface Props {
  jugador: JugadorConClub;
  /** El ultimo que uso. Es opcional al cargar un partido. */
  dorsal?: string | null;
  companeros: readonly JugadorConClub[];
  /** Una por partido de la temporada elegida. */
  filas: readonly FilaBoxscore[];
  /** Con quienes se compara para decir el puesto. Sin esto no se dice. */
  lideres?: readonly Lider[];
  /** Si juega en el club activo: va en naranja. */
  propio: boolean;
  /** Las pestañas y la temporada. */
  children: ReactNode;
}

/** El jugador en el estadio: numero, nombre, promedios, puesto en el equipo y accesos a sus compañeros. */
export function PortadaJugador({ jugador, dorsal, companeros, filas, lideres, propio, children }: Props) {
  const datos = [
    jugador.club ?? "Sin club",
    dorsal && `Camiseta ${dorsal}`,
    jugador.anioNacimiento && `Nació en ${jugador.anioNacimiento}`,
  ];
  const dato = (nombre: string, valor: string, puesto?: number | null) => (
    <div key={nombre} className="flex flex-col">
      <dt className="text-foreground/80">{nombre}</dt>
      <dd className="cifra text-5xl leading-none sm:text-6xl">{valor}</dd>
      {puesto != null && (
        <dd className={cn("mt-1.5 text-sm font-bold", puesto === 1 && propio && "text-marca-texto")}>{puesto}.º del equipo</dd>
      )}
    </div>
  );
  return (
    <Estadio trasLaBarra>
      <div className="mx-auto flex min-h-90 max-w-[90rem] flex-col justify-between gap-6 px-4 pt-2 pb-6 sm:px-8">
        <div className="flex items-start justify-between gap-4 max-sm:flex-col">
          {companeros.length > 0 && (
            <nav aria-label="Compañeros" className="-m-1 max-w-full min-w-0 overflow-x-auto p-1 [scrollbar-width:thin]">
              <ul className="flex gap-1.5">
                {companeros.map(({ id, nombre_completo }) => (
                  <li key={id}>
                    <Link
                      href={`/jugadores/ver?id=${id}`}
                      className="flex h-9 items-center rounded-full bg-background/80 px-4 text-sm font-semibold whitespace-nowrap outline-none hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring"
                    >
                      {nombre_completo}
                    </Link>
                  </li>
                ))}
              </ul>
            </nav>
          )}
          <Button asChild variant="outline" className="ml-auto max-sm:ml-0">
            <Link href="/jugadores">Volver a jugadores</Link>
          </Button>
        </div>
        <div className="flex flex-wrap items-end justify-between gap-x-10 gap-y-6">
          <div className="flex min-w-0 flex-[1_1_20rem] items-end gap-5 sm:gap-8">
            {dorsal ? (
              <p
                aria-hidden // ya esta escrito abajo, en "Camiseta 7"
                className={cn("cifra text-8xl leading-[0.8] lg:text-[12rem]", propio ? "text-marca" : "text-rival")}
              >
                {dorsal}
              </p>
            ) : (
              <EscudoClub nombre={jugador.club ?? jugador.nombre_completo} rival={!propio} className="h-20 lg:h-32" />
            )}
            <div className="min-w-0 space-y-1">
              <h1 className="cifra text-4xl leading-none text-balance sm:text-6xl">{jugador.nombre_completo}</h1>
              <p className="text-foreground/80">{datos.filter(Boolean).join(" · ")}</p>
            </div>
          </div>
          {filas.length > 0 && (
            <dl aria-label="Promedios por partido" className="flex flex-wrap gap-x-8 gap-y-4">
              {dato("Partidos", String(filas.length))}
              {PROMEDIOS.map(([nombre, deFila, deLider]) =>
                dato(
                  nombre,
                  decimal(sumar(filas, deFila) / filas.length),
                  lideres && puestoDe(jugador.id, lideres, deLider),
                ),
              )}
            </dl>
          )}
        </div>
        {filas.length > 0 && <div className="flex flex-wrap items-center justify-between gap-3">{children}</div>}
      </div>
    </Estadio>
  );
}
