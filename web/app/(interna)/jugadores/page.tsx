"use client";

import { Merge, Search } from "lucide-react";
import { useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { DarDeBaja, EditarJugador, EliminarJugador } from "@/components/jugadores/acciones-jugador";
import { AltaJugador } from "@/components/jugadores/alta-jugador";
import { FusionarJugador, PosiblesDuplicados } from "@/components/jugadores/fusionar-jugador";
import { Opciones } from "@/components/opciones";
import { Pagina } from "@/components/pagina";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { type Club, usePlantel } from "@/lib/api/clubes";
import { type Jugador, type JugadorConClub, useTodosLosJugadores } from "@/lib/api/jugadores";
import { useSesion } from "@/lib/api/sesion";
import { coincide } from "@/lib/texto";

const ALCANCES = [
  { valor: "club", texto: "Del club" },
  { valor: "todos", texto: "En todos los clubes" },
] as const;
type Alcance = (typeof ALCANCES)[number]["valor"];

/** El plantel del club activo: buscar, sumar, corregir y dar de baja (US-112). */
export default function Jugadores() {
  const club = useSesion().data?.club_activo;
  const [alcance, setAlcance] = useState<Alcance>("club");
  const [busqueda, setBusqueda] = useState("");
  if (!club) return null; // el marco ya lleva a elegir uno
  return (
    <Pagina titulo="Jugadores" subtitulo={`Plantel de ${club.nombre}`} acciones={<AltaJugador club={club} />}>
      <div className="flex flex-wrap items-center gap-3">
        <div className="relative w-full max-w-sm">
          <Search aria-hidden className="absolute top-3.5 left-4 size-5 text-muted-foreground" />
          <Input
            type="search"
            aria-label="Buscar jugador"
            placeholder="Buscar por nombre"
            value={busqueda}
            onChange={(evento) => setBusqueda(evento.target.value)}
            className="rounded-full bg-card pl-12"
          />
        </div>
        <Opciones nombre="Qué jugadores ver" opciones={ALCANCES} elegida={alcance} alElegir={setAlcance} />
      </div>
      {alcance === "club" ? <Plantel club={club} busqueda={busqueda} /> : <Todos club={club} busqueda={busqueda} />}
    </Pagina>
  );
}

interface ListaProps {
  club: Club;
  busqueda: string;
}

const SIN_COINCIDENCIAS = "No se encontraron jugadores con ese nombre.";
const JUGADOR = {
  titulo: "Jugador",
  celda: (jugador: { nombre_completo: string }) => <span className="font-bold">{jugador.nombre_completo}</span>,
};
/** Del club propio: con el mouse encima, el nombre toma su color. */
const JUGADOR_PROPIO = {
  ...JUGADOR,
  celda: (jugador: Jugador) => (
    <span className="font-bold transition-colors group-hover/fila:text-marca-texto">{jugador.nombre_completo}</span>
  ),
};
const ANIO = {
  titulo: "Año",
  celda: (jugador: { anioNacimiento: number | null }) => jugador.anioNacimiento ?? "—",
  numerica: true,
};

function Plantel({ club, busqueda }: ListaProps) {
  const { data: plantel, error, mutate } = usePlantel(club.idClub);
  if (error) return <FalloLista error={error} alReintentar={() => void mutate()} />;
  if (!plantel) return <Skeleton className="h-64" />;
  const columnas: Columna<Jugador>[] = [
    JUGADOR_PROPIO,
    ANIO,
    {
      titulo: "Acciones",
      celda: (jugador) => (
        <div className="flex justify-end">
          <EditarJugador club={club} jugador={jugador} />
          <DarDeBaja club={club} jugador={jugador} />
          <EliminarJugador club={club} jugador={jugador} />
        </div>
      ),
      numerica: true,
    },
  ];
  return (
    <TablaDatos
      nombre="Jugadores del club"
      columnas={columnas}
      filas={plantel.filter((jugador) => coincide(jugador.nombre_completo, busqueda))}
      clave={(jugador) => jugador.id}
      vacio={{
        mensaje: plantel.length
          ? SIN_COINCIDENCIAS
          : "Este club todavía no tiene jugadores. Cargá el primero con «Nuevo jugador».",
      }}
    />
  );
}

function Todos({ club, busqueda }: ListaProps) {
  const { data: jugadores, error, mutate } = useTodosLosJugadores();
  if (error) return <FalloLista error={error} alReintentar={() => void mutate()} />;
  if (!jugadores) return <Skeleton className="h-64" />;
  const columnas: Columna<JugadorConClub>[] = [
    JUGADOR,
    ANIO,
    { titulo: "Club actual", celda: (jugador) => jugador.club ?? "Sin club" },
    {
      titulo: "Acciones",
      // Solo se borra al que no tiene club: los demas, desde el suyo
      celda: (jugador) => (
        <div className="flex justify-end">
          <FusionarJugador
            club={club}
            jugador={jugador}
            disparador={
              <Button
                variant="ghost"
                size="icon"
                aria-label={`Fusionar a ${jugador.nombre_completo} con otro`}
                title="Fusionar con otro"
              >
                <Merge aria-hidden />
              </Button>
            }
          />
          {!jugador.club && <EliminarJugador club={club} jugador={jugador} />}
        </div>
      ),
      numerica: true,
    },
  ];
  return (
    <>
      <PosiblesDuplicados club={club} />
      <TablaDatos
        nombre="Jugadores de todos los clubes"
        columnas={columnas}
        filas={jugadores.filter((jugador) => coincide(jugador.nombre_completo, busqueda))}
        clave={(jugador) => jugador.id}
        vacio={{ mensaje: jugadores.length ? SIN_COINCIDENCIAS : "Todavía no hay jugadores cargados." }}
      />
    </>
  );
}

function FalloLista(props: Pick<Parameters<typeof AvisoError>[0], "error" | "alReintentar">) {
  return <AvisoError titulo="No se pudieron cargar los jugadores" {...props} />;
}
