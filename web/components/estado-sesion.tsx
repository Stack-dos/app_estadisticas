"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Skeleton } from "@/components/ui/skeleton";
import { useSesion } from "@/lib/api/sesion";

/** Lo primero que se le pide a la API. Con una sesion recordada pasa directo a Inicio. */
export function EstadoSesion() {
  const { data: sesion, error, mutate } = useSesion();
  const router = useRouter();
  const conSesion = Boolean(sesion?.usuario);

  useEffect(() => {
    if (conSesion) router.replace("/inicio");
  }, [conSesion, router]);

  if (error) return <AvisoError titulo="No se pudo abrir StatsPro" error={error} alReintentar={() => void mutate()} />;
  if (!sesion || conSesion) return <Skeleton className="h-6 w-64" role="status" aria-label="Conectando" />;
  return <p>Todavía no iniciaste sesión.</p>;
}
