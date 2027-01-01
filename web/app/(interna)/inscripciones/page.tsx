"use client";

import Link from "next/link";
import { useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Campo } from "@/components/campo";
import { Casilla } from "@/components/casilla";
import { Confirmacion } from "@/components/dialogo";
import { Formulario, type Valores } from "@/components/formulario";
import { Pagina } from "@/components/pagina";
import { Selector } from "@/components/selector";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Tarjeta } from "@/components/tarjeta";
import { PestanasTorneos } from "@/components/torneos/pestanas";
import { useFiltros } from "@/components/torneos/filtros";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { type Club, useInscripciones } from "@/lib/api/clubes";
import { api, pedir } from "@/lib/api/cliente";
import { ErrorApi, errorDeDato } from "@/lib/api/errores";
import {
  type Inscripcion,
  useAccionesInscripciones,
  useCategorias,
  useCompetencias,
  useLista,
} from "@/lib/api/torneos";
import { useSesion } from "@/lib/api/sesion";
import { cantidad, hoy } from "@/lib/texto";

/** Los torneos en los que juega el club, con su lista de buena fe (US-107 y US-114). */
export default function Inscripciones() {
  const club = useSesion().data?.club_activo;
  if (!club) return null; // el marco ya lleva a elegir uno
  return (
    <Pagina titulo="Inscripciones" subtitulo={`Torneos que juega ${club.nombre}`}>
      <PestanasTorneos />
      <Contenido club={club} />
    </Pagina>
  );
}

function Contenido({ club }: { club: Club }) {
  const {
    data: inscripciones,
    error: errorInscripciones,
    mutate: recargarInscripciones,
  } = useInscripciones(club.idClub);
  const { data: competencias, error: errorCompetencias, mutate: recargarCompetencias } = useCompetencias();
  const { data: categorias, error: errorCategorias, mutate: recargarCategorias } = useCategorias();
  const { inscribir, agregarJugadores } = useAccionesInscripciones(club.idClub);
  const [idCompetencia, setIdCompetencia] = useState("");
  const [resultado, setResultado] = useState("");

  const porCompetencia = new Map((competencias ?? []).map((c) => [c.idCompetencia, c] as const));
  const porCategoria = new Map((categorias ?? []).map((c) => [c.idCategoria, c] as const));
  // Solo las que el club juega: el filtro no ofrece categorias que no tienen ninguna inscripcion
  const categoriasInscriptas = (categorias ?? []).filter((c) =>
    inscripciones?.some((i) => i.idCategoria === c.idCategoria),
  );
  const { visibles, filtros } = useFiltros(inscripciones ?? [], categoriasInscriptas, (ins) => ({
    anio: porCompetencia.get(ins.idCompetencia)?.anio,
    idCategorias: [ins.idCategoria],
  }));

  const error = errorInscripciones ?? errorCompetencias ?? errorCategorias;
  const reintentar = () => {
    void recargarInscripciones();
    void recargarCompetencias();
    void recargarCategorias();
  };

  const competencia = porCompetencia.get(Number(idCompetencia)); // "" da 0: no hay competencia con ese id
  const columnas: Columna<Inscripcion>[] = [
    {
      titulo: "Competencia",
      celda: (ins) => <span className="font-bold">{porCompetencia.get(ins.idCompetencia)?.nombre ?? "—"}</span>,
    },
    {
      titulo: "Año",
      celda: (ins) => porCompetencia.get(ins.idCompetencia)?.anio ?? "—",
      numerica: true,
    },
    {
      titulo: "Categoría",
      celda: (ins) => porCategoria.get(ins.idCategoria)?.nombre ?? "—",
    },
    {
      titulo: "Jugadores en la lista",
      celda: (ins) => <CantidadJugadores idInscripcion={ins.idInscripcion} />,
      numerica: true,
    },
    {
      titulo: "Acciones",
      celda: (ins) => (
        <DarDeBaja
          club={club}
          inscripcion={ins}
          etiqueta={`${porCompetencia.get(ins.idCompetencia)?.nombre ?? "—"} (${porCompetencia.get(ins.idCompetencia)?.anio ?? "—"}) ${porCategoria.get(ins.idCategoria)?.nombre ?? "—"}`}
        />
      ),
      numerica: true,
    },
  ];

  async function sumarPlantel(idInscripcion: number): Promise<string> {
    // La inscripcion ya quedo guardada: si falla el plantel, se avisa aparte y no como fallo de la inscripcion
    try {
      const plantel = await pedir(
        api.GET("/api/clubes/{id_club}/jugadores", {
          params: { path: { id_club: club.idClub } },
        }),
      );
      if (plantel.length === 0) {
        return "Club inscripto. Todavía no tenés jugadores: cargalos en Jugadores y sumalos a la lista.";
      }
      const { agregados, rechazados } = await agregarJugadores(
        idInscripcion,
        plantel.map((jugador) => jugador.id),
      );
      const sumados =
        agregados.length === 1
          ? "Se agregó 1 jugador"
          : `Se agregaron ${cantidad(agregados.length, "jugador", "jugadores")}`;
      const no = rechazados.length
        ? ` ${rechazados.length === 1 ? "1 no entró: revisalo" : `${rechazados.length} no entraron: revisalos`} en Listas de buena fe.`
        : "";
      return `Club inscripto. ${sumados} a la lista.${no}`;
    } catch (error) {
      if (!(error instanceof ErrorApi)) throw error; // un bug: que se vea, no que parezca un error de la API
      return "Club inscripto, pero no se pudo sumar el plantel: hacelo en Listas de buena fe.";
    }
  }

  async function alEnviar(valores: Valores) {
    setResultado("");
    // La fecha no se valida aca: la revisa la API. Sin competencia o categoria no hay id para mandar
    if (!valores.idCompetencia) throw errorDeDato("Elegí una competencia.");
    if (!valores.idCategoria) throw errorDeDato("Elegí una categoría.");
    const inscripcion = await inscribir({
      idCompetencia: Number(valores.idCompetencia),
      idCategoria: Number(valores.idCategoria),
      fechaPresentacion: valores.fecha ?? "",
    });
    // Formulario hace reset() al salir bien; si no, el select controlado quedaria con el valor viejo
    setIdCompetencia("");
    setResultado(valores.plantel ? await sumarPlantel(inscripcion.idInscripcion) : "Club inscripto.");
  }

  return (
    <div className="grid items-start gap-5 lg:grid-cols-[1fr_24rem]">
      {error ? (
        <AvisoError titulo="No se pudieron cargar las inscripciones" error={error} alReintentar={reintentar} />
      ) : !inscripciones || !competencias || !categorias ? (
        <Skeleton className="h-64" />
      ) : (
        <div className="space-y-4">
          {filtros}
          <TablaDatos
            nombre="Inscripciones del club"
            columnas={columnas}
            filas={visibles}
            clave={(ins) => ins.idInscripcion}
            vacio={{
              mensaje: inscripciones.length
                ? "Ningún torneo coincide con los filtros."
                : "Tu club todavía no está inscripto en ningún torneo. Inscribilo con el formulario.",
            }}
          />
        </div>
      )}
      <Tarjeta titulo="Inscribir club">
        <Formulario boton="Inscribir club" siFalla="No se pudo inscribir al club" alEnviar={alEnviar}>
          <Selector
            etiqueta="Competencia"
            name="idCompetencia"
            value={idCompetencia}
            onChange={(evento) => setIdCompetencia(evento.target.value)}
            sinElegir="Elegí una competencia"
            opciones={(competencias ?? []).map((c) => ({
              valor: c.idCompetencia,
              texto: `${c.nombre} (${c.anio})`,
            }))}
          />
          {/* La key hace que se vacie al cambiar de competencia: las categorias son de cada una */}
          <Selector
            key={idCompetencia}
            etiqueta="Categoría"
            name="idCategoria"
            disabled={!idCompetencia}
            sinElegir="Elegí una categoría"
            opciones={(competencia?.categorias ?? []).map((c) => ({
              valor: c.idCategoria,
              texto: c.nombre,
            }))}
          />
          {competencia && competencia.categorias.length === 0 && (
            <p className="text-muted-foreground">
              Esa competencia todavía no tiene categorías. Agregalas en{" "}
              <Link href="/competencias" className="underline">
                Competencias
              </Link>
              .
            </p>
          )}
          <Campo etiqueta="Fecha de presentación" name="fecha" type="date" defaultValue={hoy()} />
          <Casilla name="plantel">Agregar todo el plantel a la lista</Casilla>
        </Formulario>
        <p role="status" className="text-muted-foreground">
          {resultado}
        </p>
      </Tarjeta>
    </div>
  );
}

/** La cantidad de jugadores de la lista. Mientras carga muestra "…"; si falla, "—". */
function CantidadJugadores({ idInscripcion }: { idInscripcion: number }) {
  const { data, error } = useLista(idInscripcion);
  if (error) return "—";
  return data?.length ?? "…";
}

function DarDeBaja({ club, inscripcion, etiqueta }: { club: Club; inscripcion: Inscripcion; etiqueta: string }) {
  const { darDeBaja } = useAccionesInscripciones(club.idClub);
  return (
    <Confirmacion
      titulo="Dar de baja inscripción"
      descripcion={`Se quita a ${club.nombre} de ${etiqueta}. También se elimina su lista de buena fe.`}
      boton="Dar de baja"
      siFalla="No se pudo dar de baja la inscripción"
      alConfirmar={() => darDeBaja(inscripcion.idInscripcion)}
      disparador={
        <Button variant="ghost" className="text-destructive" aria-label={`Dar de baja de ${etiqueta}`}>
          Dar de baja
        </Button>
      }
    />
  );
}
