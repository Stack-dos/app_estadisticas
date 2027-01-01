"use client";

import Link from "next/link";

import { AvisoError } from "@/components/aviso-error";
import { Pagina } from "@/components/pagina";
import { Marcador } from "@/components/partidos/marcador";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { Club } from "@/lib/api/clubes";
import { type Lider, useLideres, usePartidos } from "@/lib/api/partidos";
import { useSesion } from "@/lib/api/sesion";

/** La primera pantalla: el ultimo resultado, los lideres del club y los accesos a lo que mas se usa. */
export default function Inicio() {
  const sesion = useSesion().data;
  if (!sesion?.usuario) return null; // el marco ya lleva al login
  const club = sesion.club_activo;
  return (
    <Pagina titulo={`Hola, ${sesion.usuario.nombre}`} acciones={club && <Accesos />}>
      {club ? (
        <>
          <UltimoPartido club={club} />
          <Lideres club={club} />
        </>
      ) : (
        <div className="flex flex-col items-start gap-4 rounded-xl bg-card p-6">
          <p>Elegí un club para empezar.</p>
          <Button asChild>
            <Link href="/clubes">Elegir club</Link>
          </Button>
        </div>
      )}
    </Pagina>
  );
}

function Accesos() {
  return (
    <>
      <Button asChild>
        <Link href="/partidos/cargar">Cargar partido</Link>
      </Button>
      <Button asChild variant="outline">
        <Link href="/partidos">Ver partidos</Link>
      </Button>
      <Button asChild variant="outline">
        <Link href="/jugadores">Jugadores</Link>
      </Button>
      <Button asChild variant="outline">
        <Link href="/listas">Listas de buena fe</Link>
      </Button>
    </>
  );
}

function UltimoPartido({ club }: { club: Club }) {
  const { data: partidos, error, mutate } = usePartidos(club.idClub);
  if (error) {
    return <AvisoError titulo="No se pudo cargar el último partido" error={error} alReintentar={() => void mutate()} />;
  }
  if (!partidos) return <Skeleton className="h-56" />;
  const ultimo = partidos.at(-1); // vienen del mas viejo al mas nuevo
  return (
    <section className="space-y-3">
      <h2 className="text-xl font-extrabold">Último partido</h2>
      {ultimo ? (
        <>
          <Marcador partido={ultimo} club={club.nombre} />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-muted-foreground">
              {ultimo.fecha} · {ultimo.competencia} ({ultimo.anioCompetencia})
            </p>
            <Button asChild variant="ghost">
              <Link href={`/partidos/ver?id=${ultimo.idPartido}`}>Ver el detalle</Link>
            </Button>
          </div>
        </>
      ) : (
        <p className="rounded-xl bg-card p-6 text-muted-foreground">Todavía no cargaste partidos de este club.</p>
      )}
    </section>
  );
}

const promedio = (valor: number) =>
  valor.toLocaleString("es-AR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

/** Las barras son de puntos, y se miden contra el que mas tiene. */
const columnas = (lideres: readonly Lider[]): Columna<Lider>[] => [
  {
    titulo: "Jugador",
    celda: (lider) => (
      <span className="flex items-center gap-3 font-bold transition-colors group-hover/fila:text-marca-texto">
        <span
          aria-hidden
          className="cifra grid size-9 shrink-0 place-items-center rounded-lg bg-muted text-xl text-foreground transition group-hover/fila:scale-108 group-hover/fila:bg-marca group-hover/fila:text-marca-foreground"
        >
          {lideres.indexOf(lider) + 1}
        </span>
        {lider.nombreJugador}
      </span>
    ),
  },
  { titulo: "PJ", celda: (lider) => lider.partidosJugados, numerica: true },
  {
    titulo: "PTS",
    celda: (lider) => {
      const maximo = Math.max(...lideres.map((otro) => otro.puntosPromedio));
      return (
        <span className="flex items-center justify-end gap-3">
          <span aria-hidden className="hidden h-3 w-40 overflow-hidden rounded-r-md bg-muted-foreground/20 sm:block lg:w-96">
            <span
              className="block h-full animate-barra rounded-r-md bg-marca"
              style={{
                width: `${maximo ? (lider.puntosPromedio / maximo) * 100 : 0}%`,
                animationDelay: `${300 + lideres.indexOf(lider) * 70}ms`,
              }}
            />
          </span>
          <b className="w-10">{promedio(lider.puntosPromedio)}</b>
        </span>
      );
    },
    numerica: true,
  },
  { titulo: "REB", celda: (lider) => promedio(lider.rebotesPromedio), numerica: true },
  { titulo: "AST", celda: (lider) => promedio(lider.asistenciasPromedio), numerica: true },
];

function Lideres({ club }: { club: Club }) {
  const { data: lideres, error, mutate } = useLideres(club.idClub);
  if (error) {
    return <AvisoError titulo="No se pudieron cargar los líderes" error={error} alReintentar={() => void mutate()} />;
  }
  if (!lideres) return <Skeleton className="h-56" />;
  return (
    <section className="space-y-3">
      <h2 className="text-xl font-extrabold">Líderes del club (promedio por partido)</h2>
      <TablaDatos
        nombre="Líderes del club"
        columnas={columnas(lideres)}
        filas={lideres}
        clave={(lider) => lider.nombreJugador}
        vacio={{ mensaje: "Los líderes aparecen cuando cargues el primer partido." }}
      />
    </section>
  );
}
