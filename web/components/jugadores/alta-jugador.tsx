"use client";

import { UserPlus } from "lucide-react";
import { useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Campo } from "@/components/campo";
import { Dialogo } from "@/components/dialogo";
import { Formulario } from "@/components/formulario";
import { CamposJugador, leerJugador } from "@/components/jugadores/campos-jugador";
import { Button } from "@/components/ui/button";
import { useAccion } from "@/lib/api/accion";
import type { Club } from "@/lib/api/clubes";
import { buscarHomonimos, type JugadorConClub, type JugadorNuevo, useAccionesJugadores } from "@/lib/api/jugadores";
import { hoy } from "@/lib/texto";

/** El boton "Nuevo jugador" y su dialogo. */
export function AltaJugador({ club }: { club: Club }) {
  return (
    <Dialogo
      titulo={`Nuevo jugador de ${club.nombre}`}
      disparador={
        <Button>
          <UserPlus aria-hidden />
          Nuevo jugador
        </Button>
      }
    >
      {(cerrar) => <Pasos club={club} cerrar={cerrar} />}
    </Dialogo>
  );
}

interface PasosProps {
  club: Club;
  cerrar: () => void;
}

/** Primero los datos. Si ya hay alguien con ese nombre, un segundo paso pregunta que hacer, para no duplicarlo. */
function Pasos({ club, cerrar }: PasosProps) {
  const { crear } = useAccionesJugadores(club.idClub);
  const [datos, setDatos] = useState<JugadorNuevo>();
  const [homonimos, setHomonimos] = useState<JugadorConClub[]>([]);

  if (datos && homonimos.length > 0) {
    return (
      <Homonimos club={club} datos={datos} homonimos={homonimos} cerrar={cerrar} volver={() => setHomonimos([])} />
    );
  }
  return (
    <Formulario
      boton="Registrar jugador"
      siFalla="No se pudo registrar el jugador"
      alEnviar={async (valores) => {
        const nuevo = { ...leerJugador(valores), fechaDesde: valores.fecha ?? "" };
        const encontrados = await buscarHomonimos(nuevo);
        if (encontrados.length > 0) {
          setDatos(nuevo);
          setHomonimos(encontrados);
          return;
        }
        await crear(nuevo);
        cerrar();
      }}
      secundarios={
        <Button variant="ghost" onClick={cerrar}>
          Cancelar
        </Button>
      }
    >
      <CamposJugador inicial={datos} />
      <Campo etiqueta="Fecha de ingreso" name="fecha" type="date" defaultValue={datos?.fechaDesde ?? hoy()} />
    </Formulario>
  );
}

interface HomonimosProps extends PasosProps {
  datos: JugadorNuevo;
  homonimos: JugadorConClub[];
  volver: () => void;
}

function Homonimos({ club, datos, homonimos, cerrar, volver }: HomonimosProps) {
  const { crear, sumar } = useAccionesJugadores(club.idClub);
  const { fallo, enCurso, ejecutar } = useAccion();

  async function hacer(titulo: string, accion: () => Promise<void>) {
    if (await ejecutar(titulo, accion)) cerrar();
  }

  return (
    <div className="space-y-5">
      <p>Ya existe un jugador con ese nombre. ¿Es la misma persona?</p>
      <ul className="space-y-2.5">
        {homonimos.map((jugador) => (
          <li key={jugador.id} className="space-y-3 rounded-xl bg-muted p-4">
            <p>
              <span className="font-bold">{jugador.nombre_completo}</span>
              {jugador.anioNacimiento && ` (${jugador.anioNacimiento})`}
              <span className="block text-muted-foreground">{jugador.club ?? "Hoy no tiene club"}</span>
            </p>
            {/* El que tiene club no se puede sumar: primero hay que darlo de baja ahi */}
            {!jugador.club && (
              <Button
                disabled={enCurso}
                onClick={() => hacer("No se pudo sumar el jugador", () => sumar(jugador.id, datos.fechaDesde))}
              >
                Sumarlo a {club.nombre}
              </Button>
            )}
          </li>
        ))}
      </ul>
      {fallo && <AvisoError {...fallo} />}
      <div className="flex flex-wrap gap-2.5">
        <Button
          variant="outline"
          disabled={enCurso}
          onClick={() => hacer("No se pudo registrar el jugador", () => crear(datos))}
        >
          Es otra persona: crearlo
        </Button>
        <Button variant="ghost" onClick={volver}>
          Volver
        </Button>
      </div>
    </div>
  );
}
