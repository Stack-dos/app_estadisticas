import { UserPlus } from "lucide-react";
import { useState } from "react";

import { Casilla } from "@/components/casilla";
import { Opciones } from "@/components/opciones";
import { type Borrador, convocadosDe, MAX_JUGADORES } from "@/components/partidos/carga";
import { PuntosPorCuarto } from "@/components/partidos/puntos-por-cuarto";
import { type Edicion, EDICION_VACIA, type ErrorCelda, type Fila } from "@/components/planilla-boxscore/modelo";
import { PlanillaBoxscore } from "@/components/planilla-boxscore/planilla";
import { TotalesEquipo } from "@/components/planilla-boxscore/totales-equipo";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import type { Club } from "@/lib/api/clubes";
import type { Jugador } from "@/lib/api/jugadores";

const MODOS = [
  { valor: "totales", texto: "Solo totales o resultado" },
  { valor: "boxscore", texto: "Boxscore por jugador" },
] as const;

interface Props {
  club: Club;
  rival: string;
  borrador: Borrador;
  cambiar: (cambio: Partial<Borrador>) => void;
  /** La lista de buena fe del club en el torneo elegido. */
  jugadores: readonly Jugador[];
  propias: readonly Fila[];
  rivales: readonly Fila[];
  cargandoRival: boolean;
  errores: { propios: readonly ErrorCelda[]; rival: readonly ErrorCelda[] };
  /** `[tu equipo, el rival]`. */
  puntos: readonly [number, number];
}

/** Paso 2: quienes jugaron y que hizo cada uno. */
export function PasoBoxscore({ club, rival, borrador, cambiar, ...props }: Props) {
  const { propias, rivales, errores, puntos } = props;
  /** Cambia una fila y deja las demas como estaban. */
  const editar = (cual: "propias" | "rivales") => (clave: string, cambio: Partial<Edicion>) =>
    cambiar({ [cual]: { ...borrador[cual], [clave]: { ...EDICION_VACIA, ...borrador[cual][clave], ...cambio } } });

  const lados = [
    { nombre: club.nombre, puntos: puntos[0], color: "text-marca-texto" },
    { nombre: rival, puntos: puntos[1], color: "" },
  ];
  const [local, visitante] = borrador.deLocal ? lados : lados.toReversed();

  return (
    // La barra de arriba y el marcador estan fijos: el margen es para que no tapen la celda a la que se llega
    <div className="space-y-8 [&_input]:scroll-mt-16">
      {/* Pegado abajo de la barra, que en una ventana angosta tiene dos renglones */}
      <div className="sticky top-35 z-20 bg-background pb-2 lg:top-21">
        <p
          role="status"
          aria-label="Marcador"
          className="flex flex-wrap items-center justify-center gap-x-3 rounded-xl bg-card px-5 py-2 text-lg font-bold"
        >
          {local.nombre} <span className={`cifra text-4xl ${local.color}`}>{local.puntos}</span> -{" "}
          <span className={`cifra text-4xl ${visitante.color}`}>{visitante.puntos}</span> {visitante.nombre}
        </p>
      </div>
      <section className="space-y-3">
        <h2 className="text-xl font-extrabold">Tu equipo: {club.nombre}</h2>
        <Convocados borrador={borrador} jugadores={props.jugadores} cambiar={cambiar} />
        {propias.length === 0 ? (
          <p className="rounded-xl bg-card p-6 text-muted-foreground">Marcá a los convocados para armar la planilla.</p>
        ) : (
          <>
            <p className="text-muted-foreground">
              Dejá vacía la fila de quien no jugó: no se guarda. Los puntos y la fila Equipo se calculan solos. Con Enter
              y las flechas pasás de celda en celda.
            </p>
            <PlanillaBoxscore
              id="propia"
              equipo={club.nombre}
              filas={propias}
              errores={errores.propios}
              alCambiar={editar("propias")}
            />
          </>
        )}
      </section>
      <section className="space-y-3">
        <div className="flex flex-wrap items-center gap-4">
          <h2 className="text-xl font-extrabold">Rival: {rival}</h2>
          <Opciones
            nombre="Qué cargar del rival"
            opciones={MODOS}
            elegida={borrador.modoRival}
            alElegir={(modoRival) => cambiar({ modoRival })}
          />
        </div>
        {borrador.modoRival === "totales" ? (
          <TotalesEquipo
            id="rival"
            equipo={rival}
            edicion={borrador.totales}
            errores={errores.rival}
            alCambiar={(totales) => cambiar({ totales })}
          />
        ) : props.cargandoRival ? (
          <Skeleton className="h-64" />
        ) : (
          <>
            <p className="text-muted-foreground">
              Si el rival ya tiene lista de buena fe en este torneo, sus jugadores aparecen solos. Los que escribas a
              mano se dan de alta en su club y su lista al guardar.
            </p>
            <PlanillaBoxscore
              id="rival"
              equipo={rival}
              rival
              filas={rivales}
              errores={errores.rival}
              alCambiar={editar("rivales")}
            />
            <Button variant="ghost" onClick={() => cambiar({ agregadas: borrador.agregadas + 1 })}>
              <UserPlus aria-hidden />
              Agregar jugador
            </Button>
          </>
        )}
      </section>
      <PuntosPorCuarto
        equipos={[club.nombre, rival]}
        periodos={borrador.periodos}
        alCambiar={(periodos) => cambiar({ periodos })}
      />
    </div>
  );
}

function Convocados({ borrador, jugadores, cambiar }: Pick<Props, "borrador" | "jugadores" | "cambiar">) {
  const convocados = convocadosDe(borrador, jugadores);
  // Abierta solo si hay que elegir. Se decide una vez: que no se cierre al marcar al primero
  const [abierta] = useState(convocados.length === 0);
  const lleno = convocados.length >= MAX_JUGADORES;
  return (
    <details open={abierta} className="rounded-xl bg-card px-5 py-4">
      <summary className="cursor-pointer font-semibold">
        Convocados: {convocados.length}/{MAX_JUGADORES}
      </summary>
      <p className="pt-2 text-muted-foreground">
        {lleno
          ? `Ya hay ${MAX_JUGADORES}, el máximo. Para sumar a otro, desmarcá a uno primero.`
          : `Marcá los que fueron al partido (hasta ${MAX_JUGADORES}): solo ellos van a la planilla.`}
      </p>
      <div className="grid gap-x-4 pt-2 sm:grid-cols-2 lg:grid-cols-4">
        {jugadores.map(({ id, nombre_completo }) => {
          const marcado = convocados.includes(id);
          return (
            <Casilla
              key={id}
              checked={marcado}
              disabled={lleno && !marcado}
              onChange={() =>
                cambiar({ convocados: marcado ? convocados.filter((otro) => otro !== id) : [...convocados, id] })
              }
            >
              {nombre_completo}
            </Casilla>
          );
        })}
      </div>
    </details>
  );
}
