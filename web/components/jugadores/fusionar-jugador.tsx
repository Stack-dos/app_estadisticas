"use client";

import { Merge } from "lucide-react";
import { type ReactNode, useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Campo } from "@/components/campo";
import { Dialogo } from "@/components/dialogo";
import { Button } from "@/components/ui/button";
import { DialogFooter } from "@/components/ui/dialog";
import { Skeleton } from "@/components/ui/skeleton";
import { useAccion } from "@/lib/api/accion";
import type { Club } from "@/lib/api/clubes";
import {
  type JugadorConClub,
  useAccionesJugadores,
  useDuplicados,
  useTodosLosJugadores,
  useVistaPreviaFusion,
} from "@/lib/api/jugadores";
import { cantidad, coincide } from "@/lib/texto";

/**
 * Los pares que podrian ser la misma persona, para unirlos sin buscarlos a mano (US-234). Empieza cerrado, asi no
 * empuja la tabla, y si no hay ninguno no ocupa lugar.
 */
export function PosiblesDuplicados({ club, soloDelClub = false }: { club: Club; soloDelClub?: boolean }) {
  const { data, error, mutate } = useDuplicados();
  if (error) {
    return <AvisoError titulo="No se pudieron buscar duplicados" error={error} alReintentar={() => void mutate()} />;
  }
  const pares = data?.filter(({ uno, otro }) => !soloDelClub || [uno.club, otro.club].includes(club.nombre));
  if (!pares?.length) return null;
  return (
    <details className="rounded-xl bg-card">
      <summary className="cursor-pointer rounded-xl p-6 transition-colors hover:bg-muted">
        <h2 className="inline text-xl font-extrabold">Posibles duplicados ({pares.length})</h2>
        <p className="mt-1 text-muted-foreground">
          Se llaman igual o parecido. Si son la misma persona, fusionalos para que sus partidos sumen juntos.
        </p>
      </summary>
      <ul className="space-y-2.5 px-6 pt-2 pb-6">
        {pares.map(({ uno, otro }) => (
          <li
            key={`${uno.id}-${otro.id}`}
            className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-muted p-4"
          >
            <div className="grid max-w-3xl flex-1 gap-x-8 gap-y-2 sm:grid-cols-2">
              <Ficha jugador={uno} />
              <Ficha jugador={otro} />
            </div>
            <FusionarJugador
              club={club}
              jugador={uno}
              otro={otro}
              disparador={
                <Button variant="outline" aria-label={`Fusionar los dos ${uno.nombre_completo}`}>
                  <Merge aria-hidden />
                  Fusionar
                </Button>
              }
            />
          </li>
        ))}
      </ul>
    </details>
  );
}

interface Props {
  club: Club;
  jugador: JugadorConClub;
  /** Con quien. Si falta, el dialogo empieza por buscarlo: sirve para los que tienen el nombre mal escrito. */
  otro?: JugadorConClub;
  disparador: ReactNode;
}

export function FusionarJugador({ club, jugador, otro, disparador }: Props) {
  return (
    <Dialogo titulo="Fusionar jugadores" disparador={disparador}>
      {(cerrar) => <Pasos club={club} jugador={jugador} otro={otro} cerrar={cerrar} />}
    </Dialogo>
  );
}

function Pasos({ club, jugador, otro, cerrar }: Omit<Props, "disparador"> & { cerrar: () => void }) {
  const [elegido, setElegido] = useState(otro);
  if (!elegido) return <Buscar jugador={jugador} alElegir={setElegido} />;
  return <Decidir club={club} jugadores={[jugador, elegido]} cerrar={cerrar} />;
}

const MAXIMO_RESULTADOS = 5;

function Buscar({ jugador, alElegir }: { jugador: JugadorConClub; alElegir: (otro: JugadorConClub) => void }) {
  const { data: jugadores = [] } = useTodosLosJugadores();
  const [busqueda, setBusqueda] = useState("");
  const encontrados = busqueda.trim()
    ? jugadores.filter(({ id, nombre_completo }) => id !== jugador.id && coincide(nombre_completo, busqueda))
    : [];
  return (
    <div className="space-y-5">
      <p>
        ¿Qué otro jugador es también <span className="font-bold">{jugador.nombre_completo}</span>?
      </p>
      <Campo
        etiqueta="Buscar al otro jugador"
        name="otro"
        type="search"
        autoComplete="off"
        autoFocus
        value={busqueda}
        onChange={(evento) => setBusqueda(evento.target.value)}
      />
      {busqueda.trim() && encontrados.length === 0 && <p>No se encontraron otros jugadores con ese nombre.</p>}
      <ul className="space-y-2.5">
        {encontrados.slice(0, MAXIMO_RESULTADOS).map((otro) => (
          <li key={otro.id}>
            <button
              type="button"
              onClick={() => alElegir(otro)}
              className="w-full cursor-pointer rounded-xl bg-muted p-4 text-left outline-none hover:bg-secondary focus-visible:ring-3 focus-visible:ring-ring"
            >
              <Ficha jugador={otro} />
            </button>
          </li>
        ))}
      </ul>
      {encontrados.length > MAXIMO_RESULTADOS && (
        <p className="text-muted-foreground">Hay más: escribí también el apellido.</p>
      )}
    </div>
  );
}

interface DecidirProps {
  club: Club;
  jugadores: [JugadorConClub, JugadorConClub];
  cerrar: () => void;
}

/**
 * Cual queda, que se mueve y la confirmacion. Arranca en el que mas partidos tiene: es el que crearon las planillas, y
 * al importar se busca ese nombre. Si queda el otro, la proxima importacion lo vuelve a dar de alta.
 */
function Decidir({ club, jugadores, cerrar }: DecidirProps) {
  const [uno, otro] = jugadores;
  const [elegido, setElegido] = useState<JugadorConClub>();
  const { fusionar } = useAccionesJugadores(club.idClub);
  // Se piden las dos: cada una cuenta los partidos del que desaparece
  const siQuedaUno = useVistaPreviaFusion(uno.id, otro.id);
  const siQuedaOtro = useVistaPreviaFusion(otro.id, uno.id);
  const error = siQuedaUno.error ?? siQuedaOtro.error;
  const partidosDeUno = siQuedaOtro.data?.partidos;
  const partidosDeOtro = siQuedaUno.data?.partidos;
  const cargado = partidosDeUno !== undefined && partidosDeOtro !== undefined;
  const queda = elegido ?? (cargado ? (partidosDeOtro > partidosDeUno ? otro : uno) : undefined);
  const absorbido = queda?.id === uno.id ? otro : uno;
  const previa = queda && (queda.id === uno.id ? siQuedaUno : siQuedaOtro).data;
  const { fallo, enCurso, ejecutar } = useAccion();
  const enComun = previa?.partidos_en_comun ?? [];

  return (
    <div className="space-y-5">
      <fieldset className="space-y-2.5">
        <legend className="mb-2.5 font-semibold">¿Cuál queda?</legend>
        {jugadores.map((jugador) => (
          <label
            key={jugador.id}
            className="flex cursor-pointer items-center gap-3 rounded-xl bg-muted p-4 has-checked:ring-2 has-checked:ring-primary has-focus-visible:ring-3 has-focus-visible:ring-ring"
          >
            <input
              type="radio"
              name="queda"
              className="size-5 shrink-0 accent-primary outline-none"
              checked={jugador.id === queda?.id}
              disabled={enCurso}
              onChange={() => setElegido(jugador)}
            />
            <Ficha jugador={jugador} partidos={jugador.id === uno.id ? partidosDeUno : partidosDeOtro} />
          </label>
        ))}
      </fieldset>
      <div aria-live="polite" className="space-y-3">
        {error && (
          <AvisoError
            titulo="No se pudo calcular qué se mueve"
            error={error}
            alReintentar={() => void Promise.all([siQuedaUno.mutate(), siQuedaOtro.mutate()])}
          />
        )}
        {!previa && !error && <Skeleton className="h-20" />}
        {previa && enComun.length > 0 && (
          <>
            <p className="font-semibold">No se pueden fusionar: los dos jugaron el mismo partido.</p>
            <ul className="list-disc pl-5">
              {enComun.map((partido, indice) => (
                <li key={indice}>{partido}</li>
              ))}
            </ul>
          </>
        )}
        {previa && enComun.length === 0 && (
          <>
            <p>
              Del otro pasan {cantidad(previa.partidos, "partido")}, {cantidad(previa.vinculos, "vínculo")} con clubes y{" "}
              {cantidad(previa.listas, "lista")} de buena fe. Después se elimina, y no se puede deshacer.
            </p>
            {previa.club_que_deja && (
              <p>
                Los dos tienen club: queda en {queda?.club} y su paso por {previa.club_que_deja} se cierra.
              </p>
            )}
          </>
        )}
      </div>
      {fallo && <AvisoError {...fallo} />}
      <DialogFooter>
        <Button
          variant="destructive"
          disabled={enCurso || !queda || !previa || enComun.length > 0}
          onClick={async () => {
            if (!queda) return;
            if (await ejecutar("No se pudieron fusionar", () => fusionar(queda.id, absorbido.id))) cerrar();
          }}
        >
          Fusionar
        </Button>
        <Button variant="ghost" onClick={cerrar}>
          Cancelar
        </Button>
      </DialogFooter>
    </div>
  );
}

function Ficha({ jugador, partidos }: { jugador: JugadorConClub; partidos?: number }) {
  return (
    <span>
      <span className="font-bold">{jugador.nombre_completo}</span>
      <span className="block text-muted-foreground">
        {jugador.anioNacimiento ?? "Sin año"} · {jugador.club ?? "Sin club"}
        {partidos !== undefined && ` · ${cantidad(partidos, "partido")}`}
      </span>
    </span>
  );
}
