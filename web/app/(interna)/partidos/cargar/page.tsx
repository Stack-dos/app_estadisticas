"use client";

import { CargaPartido } from "@/components/partidos/asistente-carga";
import { useSesion } from "@/lib/api/sesion";

/** Cargar un partido nuevo del club activo (US-113). */
export default function CargarPartido() {
  const club = useSesion().data?.club_activo;
  if (!club) return null; // el marco ya lleva a elegir uno
  return <CargaPartido key={club.idClub} club={club} idPartido={null} />;
}
