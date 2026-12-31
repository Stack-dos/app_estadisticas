"use client";

import { useRouter } from "next/navigation";
import { type ReactNode, useEffect } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Skeleton } from "@/components/ui/skeleton";
import { type Sesion, useSesion } from "@/lib/api/sesion";

/** Espera a saber si hay alguien logueado. Mientras tanto, o si la API no contesta, lo muestra. */
export function ConSesion({ children }: { children: (sesion: Sesion) => ReactNode }) {
  const { data: sesion, error, mutate } = useSesion();
  if (error) {
    return (
      <Centrado>
        <AvisoError titulo="No se pudo abrir StatsPro" error={error} alReintentar={() => void mutate()} />
      </Centrado>
    );
  }
  return sesion ? children(sesion) : <Conectando />;
}

/** Pasa a otra pantalla. Reemplaza a la actual en el historial: "Atrás" no vuelve a una que redirige. */
export function Redirigir({ a }: { a: string }) {
  const router = useRouter();
  useEffect(() => router.replace(a), [a, router]);
  return <Conectando />;
}

function Conectando() {
  return (
    <Centrado>
      <Skeleton className="h-6 w-64" role="status" aria-label="Conectando" />
    </Centrado>
  );
}

function Centrado({ children }: { children: ReactNode }) {
  return <main className="flex min-h-dvh items-center justify-center p-6">{children}</main>;
}
