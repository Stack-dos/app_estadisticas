"use client";

import { Plus } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Pagina, PaginaConPortada } from "@/components/pagina";
import { GraficosTiro } from "@/components/partidos/graficos-tiro";
import { TablaPromedios, TablasTotales } from "@/components/partidos/lideres";
import { Marcador, textoResultado } from "@/components/partidos/marcador";
import { PartidosAnteriores, ResumenClub } from "@/components/partidos/resumen-club";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { Club } from "@/lib/api/clubes";
import { useLideres, usePartido, usePartidos } from "@/lib/api/partidos";
import { useSesion } from "@/lib/api/sesion";

/** La primera pantalla: el ultimo resultado, en el estadio, como viene el club y sus lideres. */
export default function Inicio() {
  const sesion = useSesion().data;
  if (!sesion?.usuario) return null; // el marco ya lleva al login
  const saludo = `Hola, ${sesion.usuario.nombre}`;
  if (sesion.club_activo) return <InicioDelClub club={sesion.club_activo} saludo={saludo} />;
  return (
    <Pagina titulo={saludo}>
      <div className="flex flex-col items-start gap-4 rounded-xl bg-card p-6">
        <p>Elegí un club para empezar.</p>
        <Button asChild>
          <Link href="/clubes">Elegir club</Link>
        </Button>
      </div>
    </Pagina>
  );
}

const CARGAR = (
  <Button asChild>
    <Link href="/partidos/cargar">
      <Plus aria-hidden />
      Cargar partido
    </Link>
  </Button>
);

function InicioDelClub({ club, saludo }: { club: Club; saludo: string }) {
  const { data: partidos, error, mutate } = usePartidos(club.idClub);
  const ultimo = partidos?.at(-1); // vienen del mas viejo al mas nuevo
  const completo = usePartido(ultimo?.idPartido ?? null);
  if (error) {
    return (
      <Pagina titulo={saludo} acciones={CARGAR}>
        <AvisoError titulo="No se pudieron cargar los partidos" error={error} alReintentar={() => void mutate()} />
      </Pagina>
    );
  }
  // Se esperan los cuartos para que el estadio no cambie de alto. Si fallan se muestra sin ellos
  if (!partidos || (ultimo && !completo.data && !completo.error)) return <Skeleton className="m-8 h-80" />;
  if (!ultimo) {
    return (
      <Pagina titulo={saludo} acciones={CARGAR}>
        <p className="rounded-xl bg-card p-6 text-muted-foreground">Todavía no cargaste partidos de este club.</p>
      </Pagina>
    );
  }
  const resultado = textoResultado(ultimo, club.nombre);
  return (
    <PaginaConPortada
      portada={
        <Marcador
          partido={ultimo}
          club={club.nombre}
          completo={completo.data?.partido}
          titulo={resultado ? `Último partido: ${resultado.toLowerCase()}` : "Último partido"}
          acciones={
            <>
              <Button asChild variant="outline">
                <Link href={`/partidos/ver?id=${ultimo.idPartido}`}>Ver el partido</Link>
              </Button>
              {CARGAR}
            </>
          }
        />
      }
    >
      <ResumenClub partidos={partidos} club={club.nombre} />
      <Lideres
        club={club}
        alLado={
          <section className="min-w-0 space-y-3">
            <TituloConEnlace titulo="Partidos anteriores" enlace="Ver todos" ruta="/partidos" />
            <PartidosAnteriores partidos={partidos} club={club.nombre} />
          </section>
        }
      />
    </PaginaConPortada>
  );
}

function TituloConEnlace({ titulo, enlace, ruta }: { titulo: string; enlace: string; ruta: string }) {
  return (
    <div className="flex flex-wrap items-baseline justify-between gap-x-4">
      <h2 className="text-xl font-extrabold">{titulo}</h2>
      <Link
        href={ruta}
        className="rounded-sm font-semibold underline underline-offset-4 outline-none focus-visible:ring-3 focus-visible:ring-ring"
      >
        {enlace}
      </Link>
    </div>
  );
}

/** Promedios, totales y graficos. `alLado` va a la derecha de los promedios, y se ve aunque los lideres fallen. */
function Lideres({ club, alLado }: { club: Club; alLado: ReactNode }) {
  const { data: lideres, error, mutate } = useLideres(club.idClub);
  return (
    <>
      <div className="grid items-start gap-5 xl:grid-cols-[1.15fr_1fr]">
        <section className="min-w-0 space-y-3">
          <TituloConEnlace titulo="Promedios por partido" enlace="Todo el plantel" ruta="/jugadores" />
          {error ? (
            <AvisoError titulo="No se pudieron cargar los promedios" error={error} alReintentar={() => void mutate()} />
          ) : lideres ? (
            <TablaPromedios lideres={lideres} />
          ) : (
            <Skeleton className="h-80" />
          )}
        </section>
        {alLado}
      </div>
      {lideres && lideres.length > 0 && (
        <>
          <section className="space-y-3">
            <h2 className="text-xl font-extrabold">Totales acumulados</h2>
            <TablasTotales lideres={lideres} />
          </section>
          <section className="space-y-3">
            <h2 className="text-xl font-extrabold">El club en general</h2>
            <GraficosTiro filas={lideres} />
          </section>
        </>
      )}
    </>
  );
}
