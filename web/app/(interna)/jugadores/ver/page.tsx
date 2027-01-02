"use client";

import Link from "next/link";
import { useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { ConId } from "@/components/con-id";
import { Historial, type PartidoJugado } from "@/components/jugadores/historial";
import { TablaTotalesJugador } from "@/components/jugadores/numeros-jugador";
import { PartidoAPartido } from "@/components/jugadores/partido-a-partido";
import { PortadaJugador } from "@/components/jugadores/portada";
import { CuandoAnota, MejoresMarcas, PesoEnElEquipo } from "@/components/jugadores/resumen-jugador";
import { Opciones } from "@/components/opciones";
import { Pagina, PaginaConPortada } from "@/components/pagina";
import { GraficosTiro } from "@/components/partidos/graficos-tiro";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useBoxscoreJugador, useTodosLosJugadores } from "@/lib/api/jugadores";
import { useLideres, usePartidos } from "@/lib/api/partidos";
import { useSesion } from "@/lib/api/sesion";

const TODAS = "todas";
const PESTANAS = [
  { valor: "resumen", texto: "Resumen" },
  { valor: "partidos", texto: "Partidos" },
  { valor: "tiro", texto: "Tiro" },
] as const;

/** La ficha de un jugador, de cualquier club (US-408): promedios, totales, graficos y sus partidos, en tres pestañas. */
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
  const [pestana, setPestana] = useState<(typeof PESTANAS)[number]["valor"]>("resumen");
  // El boxscore trae lo que hizo el jugador; el rival, la fecha y el resultado estan en el listado de partidos
  const pedidos = [useTodosLosJugadores(), useBoxscoreJugador(id), usePartidos(null)] as const;
  const [jugadores, boxscore, listado] = pedidos;
  // El puesto se dice solo si jugo siempre en el mismo club. Si este pedido falla, la ficha se ve sin el
  const clubes = [...new Set(boxscore.data?.map((fila) => fila.idClub))];
  const lideres = useLideres(clubes.length === 1 ? clubes[0] : null);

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

  return (
    <PaginaConPortada
      portada={
        <PortadaJugador
          jugador={jugador}
          dorsal={boxscore.data.findLast((fila) => fila.dorsal)?.dorsal}
          companeros={jugadores.data!.filter((otro) => otro.club && otro.club === jugador.club && otro.id !== id)}
          filas={filas}
          // Los lideres suman todos los años: con uno elegido, el puesto seria de otra cuenta
          lideres={temporada === TODAS ? lideres.data : undefined}
          propio={jugador.club === propio}
        >
          <Opciones nombre="Qué ver del jugador" opciones={PESTANAS} elegida={pestana} alElegir={setPestana} />
          {temporadas.length > 1 && (
            <Opciones
              nombre="Temporada"
              opciones={[{ valor: TODAS, texto: "Todas" }, ...temporadas.map((anio) => ({ valor: anio, texto: anio }))]}
              elegida={temporada}
              alElegir={setTemporada}
            />
          )}
        </PortadaJugador>
      }
    >
      {filas.length > 0 && pestana === "resumen" && (
        <>
          <div className="grid gap-5 xl:grid-cols-[1.45fr_1fr]">
            <PartidoAPartido partidos={elegidos} />
            <MejoresMarcas partidos={elegidos} />
          </div>
          <div className="grid gap-5 lg:grid-cols-2">
            <CuandoAnota partidos={elegidos} />
            <PesoEnElEquipo partidos={elegidos} />
          </div>
          <section className="space-y-3">
            <h2 className="text-xl font-extrabold">Promedios y totales</h2>
            <TablaTotalesJugador filas={filas} />
          </section>
        </>
      )}
      {filas.length > 0 && pestana === "tiro" && <GraficosTiro filas={filas} />}
      {(filas.length === 0 || pestana === "partidos") && <Historial partidos={elegidos} propio={propio} />}
    </PaginaConPortada>
  );
}
