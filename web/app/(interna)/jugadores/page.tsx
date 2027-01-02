"use client";

import { Merge, Search } from "lucide-react";
import { type ReactNode, useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { DarDeBaja, EditarJugador, EliminarJugador } from "@/components/jugadores/acciones-jugador";
import { AltaJugador } from "@/components/jugadores/alta-jugador";
import { FusionarJugador, PosiblesDuplicados } from "@/components/jugadores/fusionar-jugador";
import { NombreJugador } from "@/components/jugadores/nombre-jugador";
import { UltimosPuntos } from "@/components/jugadores/ultimos-puntos";
import { Opciones } from "@/components/opciones";
import { Pagina } from "@/components/pagina";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { type Club, usePlantel } from "@/lib/api/clubes";
import { type Jugador, type JugadorConClub, useTodosLosJugadores } from "@/lib/api/jugadores";
import { type Lider, useLideres } from "@/lib/api/partidos";
import { useSesion } from "@/lib/api/sesion";
import { textoMinutos } from "@/lib/minutos";
import { coincide, decimal } from "@/lib/texto";

const ALCANCES = [
  { valor: "club", texto: "Del club" },
  { valor: "todos", texto: "En todos los clubes" },
] as const;
type Alcance = (typeof ALCANCES)[number]["valor"];

/** El plantel del club activo, con lo que promedia cada uno: buscar, sumar, corregir y dar de baja (US-112). */
export default function Jugadores() {
  const club = useSesion().data?.club_activo;
  const [alcance, setAlcance] = useState<Alcance>("club");
  const [busqueda, setBusqueda] = useState("");
  if (!club) return null; // el marco ya lleva a elegir uno
  return (
    <Pagina titulo="Jugadores" subtitulo={`Plantel de ${club.nombre}. Los números son por partido.`} acciones={<AltaJugador club={club} />}>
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
  celda: (jugador: { id: number; nombre_completo: string }) => (
    <NombreJugador id={jugador.id} nombre={jugador.nombre_completo} />
  ),
};
/** Del club propio: con el mouse encima, el nombre toma su color. */
const JUGADOR_PROPIO = {
  ...JUGADOR,
  celda: (jugador: Jugador) => (
    <span className="transition-colors group-hover/fila:text-marca-texto">{JUGADOR.celda(jugador)}</span>
  ),
};
const ANIO = {
  titulo: "Año",
  celda: (jugador: { anioNacimiento: number | null }) => jugador.anioNacimiento ?? "—",
  numerica: true,
};

function Plantel({ club, busqueda }: ListaProps) {
  const pedido = usePlantel(club.idClub);
  const lideres = useLideres(club.idClub); // de aca salen los numeros de cada uno
  const error = pedido.error ?? lideres.error;
  if (error) {
    return <FalloLista error={error} alReintentar={() => void Promise.all([pedido.mutate(), lideres.mutate()])} />;
  }
  if (!pedido.data || !lideres.data) return <Skeleton className="h-64" />;
  const plantel = pedido.data;
  const numeros = new Map(lideres.data.map((lider) => [lider.idJugador, lider]));
  // Solo los que estan en la tabla: alguien que ya se fue del club no achica las barras de los demas
  const maximo = Math.max(0, ...plantel.flatMap(({ id }) => numeros.get(id)?.ultimosPuntos ?? []));
  const numero = (titulo: string, valor: (lider: Lider) => ReactNode): Columna<Jugador> => ({
    titulo,
    celda: ({ id }) => {
      const lider = numeros.get(id);
      return lider ? valor(lider) : "—"; // todavia no jugo
    },
    numerica: true,
  });
  const columnas: Columna<Jugador>[] = [
    JUGADOR_PROPIO,
    ANIO,
    numero("PJ", (l) => l.partidosJugados),
    numero("Min", (l) => textoMinutos(l.minutos / l.partidosJugados)),
    numero("PTS", (l) => <b>{decimal(l.puntos / l.partidosJugados)}</b>),
    numero("REB", (l) => decimal((l.rebotesOf + l.rebotesDef) / l.partidosJugados)),
    numero("AST", (l) => decimal(l.asistencias / l.partidosJugados)),
    {
      ...numero("Últimos 5", (l) => <UltimosPuntos puntos={l.ultimosPuntos} maximo={maximo} />),
      numerica: false,
    },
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
    <>
      <PosiblesDuplicados club={club} soloDelClub />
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
    </>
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
