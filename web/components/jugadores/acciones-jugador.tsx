"use client";

import { Pencil, Trash2, UserMinus } from "lucide-react";

import { Campo } from "@/components/campo";
import { Confirmacion, Dialogo } from "@/components/dialogo";
import { Formulario } from "@/components/formulario";
import { CamposJugador, leerJugador } from "@/components/jugadores/campos-jugador";
import { Button } from "@/components/ui/button";
import type { Club } from "@/lib/api/clubes";
import { type Jugador, useAccionesJugadores } from "@/lib/api/jugadores";
import { hoy } from "@/lib/texto";

interface Props {
  club: Club;
  jugador: Jugador;
}

export function EditarJugador({ club, jugador }: Props) {
  const { editar } = useAccionesJugadores(club.idClub);
  return (
    <Dialogo
      titulo="Editar jugador"
      disparador={
        <Button variant="ghost" size="icon" aria-label={`Editar a ${jugador.nombre_completo}`} title="Editar">
          <Pencil aria-hidden />
        </Button>
      }
    >
      {(cerrar) => (
        <Formulario
          boton="Guardar"
          siFalla="No se pudo guardar el jugador"
          alEnviar={async (valores) => {
            await editar(jugador.id, leerJugador(valores));
            cerrar();
          }}
          secundarios={
            <Button variant="ghost" onClick={cerrar}>
              Cancelar
            </Button>
          }
        >
          <CamposJugador inicial={jugador} />
        </Formulario>
      )}
    </Dialogo>
  );
}

export function DarDeBaja({ club, jugador }: Props) {
  const { darDeBaja } = useAccionesJugadores(club.idClub);
  return (
    <Dialogo
      titulo={`Dar de baja a ${jugador.nombre_completo}`}
      descripcion={`Deja de ser parte de ${club.nombre} desde esta fecha. Sus partidos y estadísticas se conservan.`}
      disparador={
        <Button
          variant="ghost"
          size="icon"
          aria-label={`Dar de baja a ${jugador.nombre_completo}`}
          title="Dar de baja"
        >
          <UserMinus aria-hidden />
        </Button>
      }
    >
      {(cerrar) => (
        <Formulario
          boton="Dar de baja"
          siFalla="No se pudo dar de baja"
          alEnviar={async ({ fecha = "" }) => {
            await darDeBaja(jugador.id, fecha);
            cerrar();
          }}
          secundarios={
            <Button variant="ghost" onClick={cerrar}>
              Cancelar
            </Button>
          }
        >
          <Campo etiqueta="Fecha de baja" name="fecha" type="date" defaultValue={hoy()} />
        </Formulario>
      )}
    </Dialogo>
  );
}

export function EliminarJugador({ club, jugador }: { club: Club; jugador: Pick<Jugador, "id" | "nombre_completo"> }) {
  const { eliminar } = useAccionesJugadores(club.idClub);
  return (
    <Confirmacion
      titulo={`¿Eliminar a ${jugador.nombre_completo}?`}
      descripcion="Se borra definitivamente. Solo se puede si no tiene partidos ni figura en listas de buena fe."
      boton="Eliminar"
      siFalla="No se pudo eliminar el jugador"
      alConfirmar={() => eliminar(jugador.id)}
      disparador={
        <Button
          variant="ghost"
          size="icon"
          className="text-destructive"
          aria-label={`Eliminar a ${jugador.nombre_completo}`}
          title="Eliminar"
        >
          <Trash2 aria-hidden />
        </Button>
      }
    />
  );
}
