"use client";

import { CargaPartido } from "@/components/partidos/asistente-carga";
import { ConIdDePartido } from "@/components/partidos/con-id";
import { Pagina } from "@/components/pagina";
import { useSesion } from "@/lib/api/sesion";

/** Editar un partido (US-114): el mismo asistente, que arranca con lo guardado. */
export default function EditarPartido() {
  const club = useSesion().data?.club_activo;
  if (!club) return null; // el marco ya lleva a elegir uno
  return (
    <ConIdDePartido>
      {(id) =>
        id === null ? (
          <Pagina titulo="Editar partido">
            <p>No se encontró el partido: puede que se haya eliminado.</p>
          </Pagina>
        ) : (
          <CargaPartido key={`${club.idClub}-${id}`} club={club} idPartido={id} />
        )
      }
    </ConIdDePartido>
  );
}
