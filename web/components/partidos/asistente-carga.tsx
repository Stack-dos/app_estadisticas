"use client";

import { ArrowLeft, ArrowRight, Save } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Pagina } from "@/components/pagina";
import {
  avisosDe,
  type Borrador,
  borradorDe,
  borradorNuevo,
  errorDeDatos,
  faltantes,
  filasPropias,
  filasRivales,
  MAX_JUGADORES,
} from "@/components/partidos/carga";
import { IndicadorPasos } from "@/components/partidos/indicador-pasos";
import { PasoBoxscore } from "@/components/partidos/paso-boxscore";
import { type Confirmacion, PasoConfirmar } from "@/components/partidos/paso-confirmar";
import { PasoDatos } from "@/components/partidos/paso-datos";
import { leerPeriodos } from "@/components/partidos/puntos-por-cuarto";
import { idCelda } from "@/components/planilla-boxscore/celda";
import {
  erroresDeFilas,
  erroresDeTotales,
  estadisticas,
  jugo,
  puntosDe,
  puntosDeTotales,
  sumar,
  totalesDe,
} from "@/components/planilla-boxscore/modelo";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAccion } from "@/lib/api/accion";
import { type Club, useInscripciones, useTodosLosClubes } from "@/lib/api/clubes";
import {
  type CargaPartido as Carga,
  type PartidoCompleto,
  useAccionesPartidos,
  usePartido,
  usePartidos,
} from "@/lib/api/partidos";
import { useCategorias, useCompetencias, useLista } from "@/lib/api/torneos";
import { normalizar } from "@/lib/texto";

/** El id provisorio de un club que todavia no existe: la API lo crea junto con el partido. */
const CLUB_NUEVO = 0;

/** Junta lo que hace falta para empezar. El asistente arranca recien con todo cargado. */
export function CargaPartido({ club, idPartido }: { club: Club; idPartido: number | null }) {
  const inscripciones = useInscripciones(club.idClub);
  const competencias = useCompetencias();
  const categorias = useCategorias();
  const clubes = useTodosLosClubes();
  const partido = usePartido(idPartido);
  const titulo = idPartido === null ? "Cargar partido" : "Editar partido";
  const volver = (
    <Button asChild variant="ghost">
      <Link href="/partidos">Volver a partidos</Link>
    </Button>
  );

  const pedidos = [inscripciones, competencias, categorias, clubes, partido];
  const error = pedidos.find((pedido) => pedido.error)?.error;
  if (error) {
    return (
      <Pagina quieta titulo={titulo} acciones={volver}>
        <AvisoError
          titulo="No se pudo abrir la planilla"
          error={error}
          alReintentar={() => pedidos.forEach((pedido) => void pedido.mutate())}
        />
      </Pagina>
    );
  }
  if (
    !inscripciones.data ||
    !competencias.data ||
    !categorias.data ||
    !clubes.data ||
    (idPartido !== null && !partido.data)
  ) {
    return (
      <Pagina quieta titulo={titulo}>
        <Skeleton className="h-64" />
      </Pagina>
    );
  }
  if (inscripciones.data.length === 0) {
    return (
      <Pagina quieta titulo={titulo} acciones={volver}>
        <div className="flex flex-col items-start gap-4 rounded-xl bg-card p-6">
          <p>Tu club todavía no está inscripto en ninguna competencia. Inscribilo para poder cargar partidos.</p>
          <Button asChild>
            <Link href="/inscripciones">Ir a Inscripciones</Link>
          </Button>
        </div>
      </Pagina>
    );
  }
  const inicial = partido.data
    ? borradorDe(partido.data, club, inscripciones.data, clubes.data)
    : borradorNuevo(inscripciones.data);
  if (typeof inicial === "string") {
    return (
      <Pagina quieta titulo={titulo} acciones={volver}>
        <p>{inicial}</p>
      </Pagina>
    );
  }
  return (
    <Pagina quieta titulo={titulo} subtitulo="Tu boxscore completo; del rival, sus totales o su boxscore.">
      <Asistente
        club={club}
        inicial={inicial}
        editado={partido.data}
        catalogo={{
          inscripciones: inscripciones.data,
          competencias: competencias.data,
          categorias: categorias.data,
          rivales: clubes.data.filter((c) => c.idClub !== club.idClub),
        }}
      />
    </Pagina>
  );
}

interface Props {
  club: Club;
  inicial: Borrador;
  editado?: PartidoCompleto;
  catalogo: Parameters<typeof PasoDatos>[0]["catalogo"];
}

function Asistente({ club, inicial, editado, catalogo }: Props) {
  const router = useRouter();
  const { guardar } = useAccionesPartidos();
  const { fallo, enCurso, ejecutar } = useAccion();
  const [paso, setPaso] = useState(0);
  const [borrador, setBorrador] = useState(inicial); // se copia una vez: refrescar los datos no pisa lo escrito
  const [aviso, setAviso] = useState<string | null>(null);
  const [revisar, setRevisar] = useState(false); // se prende al intentar avanzar: ahi se marcan las celdas
  const [confirmacion, setConfirmacion] = useState<Confirmacion | null>(null);

  const cambiar = (cambio: Partial<Borrador>) => {
    setAviso(null);
    setBorrador((antes) => ({ ...antes, ...cambio }));
  };

  // --- Lo que se calcula a partir del borrador. No se guarda: se rehace en cada dibujo
  const inscripcion = catalogo.inscripciones.find((i) => i.idInscripcion === borrador.idInscripcion);
  const rivalExistente = catalogo.rivales.find((c) => normalizar(c.nombre) === normalizar(borrador.rival));
  const rival = rivalExistente?.nombre ?? borrador.rival.trim();
  const lista = useLista(borrador.idInscripcion);
  const inscripcionesRival = useInscripciones(rivalExistente?.idClub ?? null);
  const inscripcionRival = inscripcionesRival.data?.find(
    (i) => i.idCompetencia === inscripcion?.idCompetencia && i.idCategoria === inscripcion.idCategoria,
  );
  const listaRival = useLista(inscripcionRival?.idInscripcion ?? null);
  const partidos = usePartidos(club.idClub);

  const jugadores = lista.data ?? [];
  const jugadoresRival = (inscripcionRival && listaRival.data) || [];
  const cargandoRival = inscripcionesRival.isLoading || listaRival.isLoading;
  const propias = filasPropias(borrador, jugadores);
  const rivales = filasRivales(borrador, jugadoresRival);
  const conTotales = borrador.modoRival === "totales";
  const puntosPropios = puntosDe(sumar(propias));
  const puntosRival = conTotales ? puntosDeTotales(borrador.totales) : puntosDe(sumar(rivales));
  const erroresPropios = erroresDeFilas(propias);
  const erroresRival = conTotales ? erroresDeTotales(borrador.totales) : erroresDeFilas(rivales);

  const errorListas = lista.error ?? inscripcionesRival.error ?? listaRival.error ?? partidos.error;
  const cargando = lista.isLoading || cargandoRival || !partidos.data;

  // Al editar: los que tenian estadisticas y ya no estan en su lista
  const idRival = rivalExistente?.idClub ?? CLUB_NUEVO;
  const perdidos =
    editado && lista.data && !cargandoRival
      ? [
          ...faltantes(editado.boxscore.filter((f) => f.idClub === club.idClub), jugadores),
          ...(conTotales ? [] : faltantes(editado.boxscore.filter((f) => f.idClub === idRival), jugadoresRival)),
        ]
      : [];

  /** Arma lo que se va a guardar, o devuelve que falta. */
  function armar(): Carga | string {
    if (!inscripcion) return "Elegí la competencia y categoría del partido.";
    if (propias.length === 0) return "Marcá los convocados del partido.";
    const [primero] = [...erroresPropios, ...erroresRival];
    if (primero) {
      const planilla = erroresPropios.length > 0 ? "propia" : "rival";
      document.getElementById(idCelda(planilla, primero.clave, primero.campo))?.focus();
      return `Revisá la planilla de ${planilla === "propia" ? club.nombre : rival}: las celdas con error están marcadas.`;
    }
    if (!propias.some(jugo)) return "Cargá las estadísticas de al menos un jugador de tu equipo.";
    if (!conTotales) {
      const cantidad = rivales.filter(jugo).length;
      if (cantidad === 0) return "Cargá al menos un jugador del rival, o elegí «Solo totales o resultado».";
      if (cantidad > MAX_JUGADORES) return `${rival} tiene ${cantidad} jugadores y en un partido entran ${MAX_JUGADORES}.`;
    }
    if (puntosPropios === puntosRival) {
      return `En básquet no hay empates: los dos equipos tienen ${puntosPropios} puntos. Si hubo prórroga, va sumada.`;
    }
    const cuartos = leerPeriodos(borrador.periodos, [club.nombre, rival], [puntosPropios, puntosRival]);
    if ("error" in cuartos) return cuartos.error;

    const { fecha, estadio, deLocal } = borrador;
    return {
      partido: {
        fecha,
        estadio: estadio.trim() || null,
        idCompetencia: inscripcion.idCompetencia,
        idCategoria: inscripcion.idCategoria,
        idClubLocal: deLocal ? club.idClub : idRival,
        idClubVisitante: deLocal ? idRival : club.idClub,
        cuartos: cuartos.pares.flatMap(([propio, ajeno], i) => [
          { idClub: club.idClub, nroCuarto: i + 1, puntos: propio },
          { idClub: idRival, nroCuarto: i + 1, puntos: ajeno },
        ]),
      },
      boxscore_propio: { idClub: club.idClub, estadisticas: estadisticas(propias) },
      ...(conTotales
        ? { rival_totales: totalesDe(borrador.totales, idRival) }
        : { rival_boxscore: { idClub: idRival, estadisticas: estadisticas(rivales) } }),
      nombre_rival_nuevo: rivalExistente ? null : rival,
    };
  }

  function siguiente() {
    if (paso === 0) {
      const error = errorDeDatos(borrador, club, jugadores);
      setAviso(error);
      if (!error) setPaso(1);
      return;
    }
    setRevisar(true);
    const carga = armar();
    if (typeof carga === "string") {
      setAviso(carga);
      return;
    }
    const torneo = {
      competencia: catalogo.competencias.find((c) => c.idCompetencia === inscripcion?.idCompetencia),
      categoria: catalogo.categorias.find((c) => c.idCategoria === inscripcion?.idCategoria),
    };
    setAviso(null);
    setConfirmacion({
      carga,
      avisos: avisosDe(carga, rival, propias, partidos.data ?? [], torneo, editado?.partido.idPartido ?? null),
      torneo: torneo.competencia ? `${torneo.competencia.nombre} (${torneo.competencia.anio}) — ${torneo.categoria?.nombre}` : "",
      equipos: [
        { nombre: club.nombre, puntos: puntosPropios, jugadores: propias.filter(jugo).length },
        { nombre: rival, puntos: puntosRival, jugadores: conTotales ? null : rivales.filter(jugo).length },
      ],
    });
    setPaso(2);
  }

  async function confirmar(carga: Carga) {
    const salioBien = await ejecutar("No se pudo guardar el partido", () =>
      guardar(carga, editado?.partido.idPartido ?? null),
    );
    if (salioBien) router.push("/partidos");
  }

  return (
    <>
      <IndicadorPasos actual={paso} />
      {perdidos.length > 0 && (
        <p role="alert" className="rounded-xl bg-aviso px-5 py-4 font-medium text-aviso-foreground">
          Ya no están en la lista de buena fe: {perdidos.join(", ")}. Si guardás, sus estadísticas se pierden.
        </p>
      )}
      {errorListas && (
        <AvisoError
          titulo="No se pudieron cargar los jugadores"
          error={errorListas}
          alReintentar={() =>
            void Promise.all([lista.mutate(), inscripcionesRival.mutate(), listaRival.mutate(), partidos.mutate()])
          }
        />
      )}
      {paso === 0 && (
        <PasoDatos
          borrador={borrador}
          catalogo={catalogo}
          // Los convocados son de una lista: con otro torneo se vuelve a proponer
          cambiar={(cambio) => cambiar("idInscripcion" in cambio ? { ...cambio, convocados: null } : cambio)}
          listaVacia={lista.data?.length === 0}
        />
      )}
      {paso === 1 && (
        <PasoBoxscore
          club={club}
          rival={rival}
          borrador={borrador}
          cambiar={cambiar}
          jugadores={jugadores}
          propias={propias}
          rivales={rivales}
          cargandoRival={cargandoRival}
          errores={revisar ? { propios: erroresPropios, rival: erroresRival } : { propios: [], rival: [] }}
          puntos={[puntosPropios, puntosRival]}
        />
      )}
      {paso === 2 && confirmacion && <PasoConfirmar confirmacion={confirmacion} club={club} />}
      {aviso && (
        <p role="alert" className="font-semibold text-destructive">
          {aviso}
        </p>
      )}
      {fallo && <AvisoError {...fallo} />}
      <div className="flex flex-wrap justify-between gap-2.5">
        <Button asChild variant="ghost">
          <Link href="/partidos">Cancelar</Link>
        </Button>
        <div className="flex gap-2.5">
          {paso > 0 && (
            <Button
              variant="outline"
              disabled={enCurso}
              onClick={() => {
                setAviso(null);
                setPaso(paso - 1);
              }}
            >
              <ArrowLeft aria-hidden />
              Atrás
            </Button>
          )}
          {paso < 2 ? (
            <Button disabled={cargando || Boolean(errorListas)} onClick={siguiente}>
              Siguiente
              <ArrowRight aria-hidden />
            </Button>
          ) : (
            <Button disabled={enCurso} onClick={() => confirmacion && void confirmar(confirmacion.carga)}>
              <Save aria-hidden />
              {editado ? "Guardar cambios" : "Guardar partido"}
            </Button>
          )}
        </div>
      </div>
    </>
  );
}
