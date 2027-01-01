"use client";

import { ArrowRight } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Pagina } from "@/components/pagina";
import { Resultado } from "@/components/partidos/marcador";
import { Selector } from "@/components/selector";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { type Club, useInscripciones, useTodosLosClubes } from "@/lib/api/clubes";
import { type PartidoResumen, usePartidos } from "@/lib/api/partidos";
import { useSesion } from "@/lib/api/sesion";
import { useCategorias, useCompetencias } from "@/lib/api/torneos";

const TODOS = "todos";

/** Los partidos del club activo, de otro club o de todos (US-112 y US-232). */
export default function Partidos() {
  const club = useSesion().data?.club_activo;
  if (!club) return null; // el marco ya lleva a elegir uno
  return (
    <Pagina
      titulo="Partidos"
      acciones={
        <Button asChild>
          <Link href="/partidos/cargar">Cargar partido</Link>
        </Button>
      }
    >
      {/* Con otro club activo se arma de nuevo: el desplegable vuelve a arrancar en el */}
      <Listado key={club.idClub} club={club} />
    </Pagina>
  );
}

function Listado({ club }: { club: Club }) {
  const [elegido, setElegido] = useState(String(club.idClub));
  const [competenciaElegida, setCompetencia] = useState("");
  const [idCategoria, setCategoria] = useState("");

  const idClub = elegido === TODOS ? null : Number(elegido);
  const clubes = useTodosLosClubes();
  const competencias = useCompetencias();
  const categorias = useCategorias();
  const inscripciones = useInscripciones(idClub);
  const partidos = usePartidos(idClub);

  const pedidos = [clubes, competencias, categorias, inscripciones, partidos];
  const error = pedidos.find((pedido) => pedido.error)?.error;
  if (error) {
    return (
      <AvisoError
        titulo="No se pudieron cargar los partidos"
        error={error}
        alReintentar={() => pedidos.forEach((pedido) => void pedido.mutate())}
      />
    );
  }
  if (!clubes.data || !competencias.data || !categorias.data) return <Skeleton className="h-64" />;

  // De un club, solo las competencias en las que esta inscripto. Con todos los clubes, todas
  const delClub = competencias.data
    .filter((c) => idClub === null || inscripciones.data?.some((i) => i.idCompetencia === c.idCompetencia))
    .sort((a, b) => b.anio - a.anio || b.nombre.localeCompare(a.nombre));
  // Si la elegida no es de este club no filtra: si no, la tabla queda vacia sin motivo a la vista
  const competencia = delClub.find((c) => String(c.idCompetencia) === competenciaElegida);
  const categoria = categorias.data.find((c) => String(c.idCategoria) === idCategoria);
  const nombreClub = clubes.data.find((c) => c.idClub === idClub)?.nombre;

  const visibles = partidos.data?.filter(
    (partido) =>
      (!competencia ||
        (partido.competencia === competencia.nombre && partido.anioCompetencia === competencia.anio)) &&
      (!categoria || partido.categoria === categoria.nombre),
  );

  return (
    <>
      <div className="flex flex-wrap gap-4">
        <Selector
          etiqueta="Club"
          className="w-72"
          value={elegido}
          onChange={(evento) => setElegido(evento.target.value)}
          opciones={[
            { valor: TODOS, texto: "Todos los clubes" },
            ...[...clubes.data]
              .sort((a, b) => a.nombre.localeCompare(b.nombre))
              .map((c) => ({
                valor: c.idClub,
                texto: c.idClub === club.idClub ? `${c.nombre} (club activo)` : c.nombre,
              })),
          ]}
        />
        <Selector
          etiqueta="Filtrar por competencia"
          className="w-72"
          sinElegir="Todas"
          value={competencia?.idCompetencia ?? ""}
          onChange={(evento) => setCompetencia(evento.target.value)}
          opciones={delClub.map((c) => ({ valor: c.idCompetencia, texto: `${c.nombre} (${c.anio})` }))}
        />
        <Selector
          etiqueta="Filtrar por categoría"
          className="w-56"
          sinElegir="Todas"
          value={idCategoria}
          onChange={(evento) => setCategoria(evento.target.value)}
          opciones={categorias.data.map((c) => ({ valor: c.idCategoria, texto: c.nombre }))}
        />
      </div>
      {!partidos.data || !visibles ? (
        <Skeleton className="h-64" />
      ) : (
        <TablaDatos
          nombre="Partidos"
          columnas={columnas(nombreClub)}
          filas={visibles}
          clave={(partido) => partido.idPartido}
          vacio={{ mensaje: mensajeVacio(partidos.data.length > 0, idClub, club) }}
        />
      )}
    </>
  );
}

function mensajeVacio(hayPartidos: boolean, idClub: number | null, activo: Club): string {
  if (hayPartidos) return "No hay partidos para mostrar con los filtros elegidos.";
  if (idClub === null) return "Todavía no hay partidos cargados.";
  return idClub === activo.idClub
    ? "Todavía no cargaste partidos de este club. Empezá con «Cargar partido»."
    : "Este club todavía no tiene partidos cargados.";
}

/** "Victoria" o "Derrota" se mira desde el club elegido. Con todos los clubes no hay desde donde: queda vacia. */
function columnas(club: string | undefined): Columna<PartidoResumen>[] {
  const equipo = (nombre: string) => <span className={nombre === club ? "font-bold" : undefined}>{nombre}</span>;
  return [
    { titulo: "Fecha", celda: (p) => p.fecha },
    { titulo: "Competencia", celda: (p) => `${p.competencia} ${p.anioCompetencia}` },
    { titulo: "Cat.", celda: (p) => p.categoria ?? "—" },
    { titulo: "Local", celda: (p) => equipo(p.clubLocal) },
    {
      titulo: "Resultado",
      celda: (p) => (
        <span className="font-extrabold">
          {p.puntosLocal ?? "—"} - {p.puntosVisitante ?? "—"}
        </span>
      ),
      numerica: true,
    },
    { titulo: "Visitante", celda: (p) => equipo(p.clubVisitante) },
    { titulo: "Para el club", celda: (p) => club && <Resultado partido={p} club={club} /> },
    {
      titulo: "Acciones",
      celda: (p) => (
        <Button asChild variant="ghost">
          <Link
            href={`/partidos/ver?id=${p.idPartido}`}
            aria-label={`Ver ${p.clubLocal} contra ${p.clubVisitante}, ${p.fecha}`}
          >
            Ver
            <ArrowRight aria-hidden className="transition-transform group-hover/fila:translate-x-1" />
          </Link>
        </Button>
      ),
      numerica: true,
    },
  ];
}
