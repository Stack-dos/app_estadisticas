"use client";

import Link from "next/link";
import { useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { ConId } from "@/components/con-id";
import { Historial, type PartidoJugado } from "@/components/jugadores/historial";
import { Promedios, TablaTotalesJugador } from "@/components/jugadores/numeros-jugador";
import { PuntosPorPartido } from "@/components/jugadores/puntos-por-partido";
import { Opciones } from "@/components/opciones";
import { Pagina } from "@/components/pagina";
import { GraficosTiro } from "@/components/partidos/graficos-tiro";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useBoxscoreJugador, useTodosLosJugadores } from "@/lib/api/jugadores";
import { usePartidos } from "@/lib/api/partidos";
import { useSesion } from "@/lib/api/sesion";

const TODAS = "todas";

/** La ficha de un jugador, de cualquier club (US-408): promedios, totales, graficos y sus partidos. */
export default function VerJugador() {
  const club = useSesion().data?.club_activo;
  if (!club) return null; // el marco ya lleva a elegir uno
  return <ConId>{(id) => <Ficha key={id} id={id} propio={club.nombre} />}</ConId>;
}

const VOLVER = (
  <Button asChild variant="ghost">
    <Link href="/jugadores">Volver a jugadores</Link>
  </Button>
);

function Ficha({ id, propio }: { id: number | null; propio: string }) {
  const [temporada, setTemporada] = useState(TODAS);
  // El boxscore trae lo que hizo el jugador; el rival, la fecha y el resultado estan en el listado de partidos
  const pedidos = [useTodosLosJugadores(), useBoxscoreJugador(id), usePartidos(null)] as const;
  const [jugadores, boxscore, listado] = pedidos;

  const error = pedidos.find((pedido) => pedido.error)?.error;
  if (error) {
    return (
      <Pagina titulo="Jugador" acciones={VOLVER}>
        <AvisoError
          titulo="No se pudo cargar la ficha"
          error={error}
          alReintentar={() => pedidos.forEach((pedido) => void pedido.mutate())}
        />
      </Pagina>
    );
  }
  const jugador = jugadores.data?.find((uno) => uno.id === id);
  if (id === null || (jugadores.data && !jugador)) {
    return (
      <Pagina titulo="Jugador" acciones={VOLVER}>
        <p>No se encontró el jugador: puede que se haya eliminado.</p>
      </Pagina>
    );
  }
  if (!jugador || !boxscore.data || !listado.data) return <Skeleton className="m-8 h-64" />;

  const porId = new Map(listado.data.map((partido) => [partido.idPartido, partido]));
  const jugados = boxscore.data.flatMap((fila): PartidoJugado[] => {
    const partido = porId.get(fila.idPartido);
    if (!partido) return []; // se borro entre un pedido y el otro
    return [{ partido, fila, rival: partido.clubLocal === fila.nombreClub ? partido.clubVisitante : partido.clubLocal }];
  });
  const temporadas = [...new Set(jugados.map(({ partido }) => String(partido.anioCompetencia)))].sort().reverse();
  const elegidos = jugados.filter(
    ({ partido }) => temporada === TODAS || String(partido.anioCompetencia) === temporada,
  );
  const filas = elegidos.map(({ fila }) => fila);
  const datos = [jugador.club ?? "Sin club", jugador.anioNacimiento && `Nació en ${jugador.anioNacimiento}`];

  return (
    <Pagina titulo={jugador.nombre_completo} subtitulo={datos.filter(Boolean).join(" · ")} acciones={VOLVER}>
      {temporadas.length > 1 && (
        <div className="flex">
          <Opciones
            nombre="Temporada"
            opciones={[{ valor: TODAS, texto: "Todas" }, ...temporadas.map((anio) => ({ valor: anio, texto: anio }))]}
            elegida={temporada}
            alElegir={setTemporada}
          />
        </div>
      )}
      {filas.length > 0 && (
        <>
          <Promedios filas={filas} />
          <PuntosPorPartido partidos={elegidos} />
          <section className="space-y-3">
            <h2 className="text-xl font-extrabold">Promedios y totales</h2>
            <TablaTotalesJugador filas={filas} />
          </section>
          <GraficosTiro filas={filas} />
        </>
      )}
      <section className="space-y-3">
        <h2 className="text-xl font-extrabold">Partidos</h2>
        <Historial partidos={elegidos} propio={propio} />
      </section>
    </Pagina>
  );
}
