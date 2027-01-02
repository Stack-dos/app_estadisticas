"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Confirmacion } from "@/components/dialogo";
import { Pagina, PaginaConPortada } from "@/components/pagina";
import { ConId } from "@/components/con-id";
import { Marcador, textoResultado } from "@/components/partidos/marcador";
import { MejoresDelPartido } from "@/components/partidos/mejores";
import { NombreClub } from "@/components/partidos/nombre-club";
import { TablaBoxscore, TablaTotales } from "@/components/partidos/tablas-estadisticas";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { Club } from "@/lib/api/clubes";
import { useAccionesPartidos, usePartido, usePartidos } from "@/lib/api/partidos";
import { useSesion } from "@/lib/api/sesion";

/** El detalle de un partido, de cualquier club (US-114): resultado, cuartos, los mejores, totales y boxscore. */
export default function VerPartido() {
  const club = useSesion().data?.club_activo;
  if (!club) return null; // el marco ya lleva a elegir uno
  return <ConId>{(id) => <Detalle id={id} club={club} />}</ConId>;
}

const VOLVER = (
  <Button asChild variant="ghost">
    <Link href="/partidos">Volver a partidos</Link>
  </Button>
);

function Detalle({ id, club }: { id: number | null; club: Club }) {
  const router = useRouter();
  const { eliminar } = useAccionesPartidos();
  const [borrado, setBorrado] = useState(false);
  // Los nombres y el resultado vienen en el listado; el partido trae los ids y los cuartos
  const listado = usePartidos(null);
  const completo = usePartido(id);

  const resumen = listado.data?.find((partido) => partido.idPartido === id);
  if (!borrado && (id === null || (listado.data && !resumen))) {
    return (
      <Pagina titulo="Partido" acciones={VOLVER}>
        <p>No se encontró el partido: puede que se haya eliminado.</p>
      </Pagina>
    );
  }
  const error = listado.error ?? completo.error;
  if (error) {
    return (
      <Pagina titulo="Partido" acciones={VOLVER}>
        <AvisoError
          titulo="No se pudo cargar el partido"
          error={error}
          alReintentar={() => void Promise.all([listado.mutate(), completo.mutate()])}
        />
      </Pagina>
    );
  }
  if (borrado || !resumen || !completo.data) return <Skeleton className="m-8 h-64" />;

  const { partido, boxscore, totales } = completo.data;
  const equipos: [number, string][] = [
    [partido.idClubLocal, resumen.clubLocal],
    [partido.idClubVisitante, resumen.clubVisitante],
  ];
  const esDelClub = equipos.some(([idClub]) => idClub === club.idClub);
  const resultado = textoResultado(resumen, club.nombre);
  const nombres = `${resumen.clubLocal} vs ${resumen.clubVisitante}`;

  return (
    <PaginaConPortada
      portada={
        <Marcador
          partido={resumen}
          club={club.nombre}
          completo={partido}
          grande
          titulo={
            resultado ? (
              <>
                <span className="sr-only">{nombres}:</span>{" "}
                {resultado}
              </>
            ) : (
              nombres
            )
          }
          acciones={
            <>
              {VOLVER}
              {/* La carga es siempre desde el club activo: un partido ajeno no se puede editar */}
              {esDelClub && (
                <Button asChild variant="outline">
                  <Link href={`/partidos/editar?id=${partido.idPartido}`}>Editar partido</Link>
                </Button>
              )}
              <Confirmacion
                titulo="Eliminar partido"
                descripcion={`Se borra ${resumen.clubLocal} ${resumen.puntosLocal ?? "—"} - ${resumen.puntosVisitante ?? "—"} ${resumen.clubVisitante} (${resumen.fecha}) con su boxscore y sus cuartos. No se puede deshacer.`}
                boton="Eliminar"
                siFalla="No se pudo eliminar el partido"
                alConfirmar={() =>
                  eliminar(resumen.idPartido, () => {
                    setBorrado(true);
                    router.replace("/partidos");
                  })
                }
                disparador={
                  <Button variant="outline" className="border-destructive text-destructive">
                    Eliminar partido
                  </Button>
                }
              />
            </>
          }
        />
      }
    >
      <MejoresDelPartido filas={boxscore} propio={club.idClub} />
      <section className="space-y-3">
        <h2 className="text-xl font-extrabold">Totales por equipo</h2>
        <TablaTotales filas={totales} idPropio={club.idClub} />
      </section>
      {equipos.map(([idClub, nombre]) => {
        const filas = boxscore.filter((fila) => fila.idClub === idClub);
        // Sin filas no hay tabla: de ese equipo se cargaron solo los totales, que ya estan arriba
        return (
          filas.length > 0 && (
            <section key={idClub} className="space-y-3">
              <h2 className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xl font-extrabold">
                Boxscore <NombreClub nombre={nombre} propio={idClub === club.idClub} />
              </h2>
              <TablaBoxscore equipo={nombre} filas={filas} />
            </section>
          )
        );
      })}
    </PaginaConPortada>
  );
}
