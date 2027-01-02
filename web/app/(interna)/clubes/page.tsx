"use client";

import { Check, Pencil, Trash2 } from "lucide-react";
import { useRouter } from "next/navigation";
import { type ReactNode, useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Campo } from "@/components/campo";
import { Confirmacion, Dialogo } from "@/components/dialogo";
import { EscudoClub } from "@/components/escudo-club";
import { Formulario } from "@/components/formulario";
import { Pagina } from "@/components/pagina";
import { Tarjeta } from "@/components/tarjeta";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAccion } from "@/lib/api/accion";
import {
  type Club,
  useAccionesClubes,
  useClubesPropios,
  useClubesRivales,
  useInscripciones,
  usePlantel,
} from "@/lib/api/clubes";
import { useAccionesSesion, useSesion } from "@/lib/api/sesion";
import { cantidad } from "@/lib/texto";

/** Crear un club, elegir con cual se trabaja y corregir los rivales (US-106 y US-114). */
export default function Clubes() {
  const sinClub = useSesion().data?.club_activo === null;
  const { crear } = useAccionesClubes();
  return (
    <Pagina titulo="Mis clubes">
      {sinClub && (
        <p className="rounded-xl bg-aviso px-5 py-4 font-medium text-aviso-foreground">
          Para usar Partidos, Jugadores y Torneos, primero creá un club o elegí uno.
        </p>
      )}
      <div className="grid items-start gap-5 lg:grid-cols-[1fr_24rem]">
        <div className="space-y-5">
          <Tarjeta titulo="Tus clubes">
            <Propios />
          </Tarjeta>
          <Rivales />
        </div>
        <Tarjeta titulo="Nuevo club">
          <Formulario
            boton="Crear club"
            siFalla="No se pudo crear el club"
            alEnviar={({ nombre = "" }) => crear(nombre)}
          >
            <Campo etiqueta="Nombre del club" name="nombre" autoComplete="off" />
          </Formulario>
        </Tarjeta>
      </div>
    </Pagina>
  );
}

function Propios() {
  const { data: clubes, error, mutate } = useClubesPropios();
  const activo = useSesion().data?.club_activo;
  const { elegirClub } = useAccionesSesion();
  const { fallo, enCurso, ejecutar } = useAccion();
  const router = useRouter();

  async function usar(club: Club) {
    if (await ejecutar("No se pudo cambiar de club", () => elegirClub(club.idClub))) router.push("/inicio");
  }

  if (error) {
    return <AvisoError titulo="No se pudieron cargar tus clubes" error={error} alReintentar={() => void mutate()} />;
  }
  if (!clubes) return <Skeleton className="h-16" />;
  if (clubes.length === 0) return <p className="text-muted-foreground">Todavía no tenés clubes. Creá el primero.</p>;
  return (
    <>
      {fallo && <AvisoError {...fallo} />}
      <ul className="divide-y">
        {clubes.map((club) => (
          <FilaClub key={club.idClub} club={club}>
            {club.idClub === activo?.idClub ? (
              <span className="flex items-center gap-2 rounded-full bg-exito px-4 py-2 font-bold text-exito-foreground">
                <Check aria-hidden className="size-5" />
                En uso
              </span>
            ) : (
              <Button variant="outline" disabled={enCurso} onClick={() => void usar(club)}>
                Usar este club
              </Button>
            )}
          </FilaClub>
        ))}
      </ul>
    </>
  );
}

/** Los rivales. Arranca cerrado, con la cantidad a la vista: puede ser una lista larga y se usa poco. */
function Rivales() {
  const { data: clubes, error, mutate } = useClubesRivales();
  const [abierto, setAbierto] = useState(false);
  if (error) {
    return <AvisoError titulo="No se pudieron cargar los rivales" error={error} alReintentar={() => void mutate()} />;
  }
  if (!clubes) return <Skeleton className="h-24" />;
  return (
    <details className="rounded-xl bg-card" onToggle={(evento) => setAbierto(evento.currentTarget.open)}>
      <summary className="cursor-pointer rounded-xl p-6 transition-colors hover:bg-muted">
        <h2 className="inline text-xl font-extrabold">Clubes rivales ({clubes.length})</h2>
        <p className="mt-1 text-muted-foreground">
          Se crean solos al cargar un partido contra un club nuevo. Si escribiste mal un nombre, corregilo acá.
        </p>
      </summary>
      {/* Las filas se arman recien al abrir: cada una le pide a la API cuantos jugadores tiene el club */}
      {abierto && (
        <div className="px-6 pb-4">
          {clubes.length === 0 ? (
            <p className="pb-2 text-muted-foreground">Todavía no hay rivales.</p>
          ) : (
            <ul className="divide-y">
              {clubes.map((club) => (
                <FilaRival key={club.idClub} club={club} />
              ))}
            </ul>
          )}
        </div>
      )}
    </details>
  );
}

function FilaRival({ club }: { club: Club }) {
  const { renombrarRival, eliminarRival } = useAccionesClubes();
  return (
    <FilaClub club={club} rival>
      <Dialogo
        titulo="Renombrar club rival"
        disparador={
          <Button variant="ghost" size="icon" aria-label={`Renombrar ${club.nombre}`} title="Renombrar">
            <Pencil aria-hidden />
          </Button>
        }
      >
        {(cerrar) => (
          <Formulario
            boton="Guardar"
            siFalla="No se pudo renombrar el club"
            alEnviar={async ({ nombre = "" }) => {
              await renombrarRival(club.idClub, nombre);
              cerrar();
            }}
            secundarios={
              <Button variant="ghost" onClick={cerrar}>
                Cancelar
              </Button>
            }
          >
            <Campo etiqueta="Nombre del club" name="nombre" defaultValue={club.nombre} autoComplete="off" autoFocus />
          </Formulario>
        )}
      </Dialogo>
      <Confirmacion
        titulo={`¿Eliminar ${club.nombre}?`}
        descripcion="Se borra con sus inscripciones y listas. Sus jugadores quedan cargados."
        boton="Eliminar"
        siFalla="No se pudo eliminar el club"
        alConfirmar={() => eliminarRival(club.idClub)}
        disparador={
          <Button
            variant="ghost"
            size="icon"
            className="text-destructive"
            aria-label={`Eliminar ${club.nombre}`}
            title="Eliminar"
          >
            <Trash2 aria-hidden />
          </Button>
        }
      />
    </FilaClub>
  );
}

function FilaClub({ club, rival, children }: { club: Club; rival?: boolean; children: ReactNode }) {
  const { data: plantel } = usePlantel(club.idClub);
  const { data: inscripciones } = useInscripciones(club.idClub);
  const categorias = new Set(inscripciones?.map(({ idCategoria }) => idCategoria));
  return (
    <li className="flex flex-wrap items-center gap-x-4 gap-y-2 py-3">
      <EscudoClub nombre={club.nombre} rival={rival} className="h-11" />
      <div className="min-w-40 flex-1">
        <p className="font-bold">{club.nombre}</p>
        <p className="min-h-6 text-muted-foreground">
          {plantel &&
            inscripciones &&
            `${cantidad(categorias.size, "categoría")}, ${cantidad(plantel.length, "jugador", "jugadores")}`}
        </p>
      </div>
      <div className="flex items-center gap-1">{children}</div>
    </li>
  );
}
