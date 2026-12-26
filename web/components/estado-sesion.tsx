"use client";

import { AvisoError } from "@/components/aviso-error";
import { Skeleton } from "@/components/ui/skeleton";
import { useSesion } from "@/lib/api/sesion";

/** Lo primero que se le pide a la API: si contesta, quien esta usando la app; si no, que hacer. */
export function EstadoSesion() {
  const { data: sesion, error, mutate } = useSesion();
  if (error) return <AvisoError titulo="No se pudo abrir StatsPro" error={error} alReintentar={() => void mutate()} />;
  if (!sesion) return <Skeleton className="h-6 w-64" role="status" aria-label="Conectando" />;
  if (!sesion.usuario) return <p>Todavía no iniciaste sesión.</p>;
  return (
    <p>
      Hola, {sesion.usuario.nombre}
      {sesion.club_activo && ` · ${sesion.club_activo.nombre}`}
    </p>
  );
}
