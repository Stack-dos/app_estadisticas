"use client";

import type { ReactNode } from "react";

import { AvisoError } from "@/components/aviso-error";
import { BarraSuperior } from "@/components/barra-superior";
import { MenuLateral } from "@/components/menu-lateral";
import { Skeleton } from "@/components/ui/skeleton";
import { useSesion } from "@/lib/api/sesion";

/** Lo que rodea a las pantallas internas. Sin una sesion abierta no las muestra. */
export function MarcoInterno({ children }: { children: ReactNode }) {
  const { data: sesion, error, mutate } = useSesion();
  if (error) {
    return (
      <Centrado>
        <AvisoError titulo="No se pudo abrir StatsPro" error={error} alReintentar={() => void mutate()} />
      </Centrado>
    );
  }
  if (!sesion) {
    return (
      <Centrado>
        <Skeleton className="h-6 w-64" role="status" aria-label="Conectando" />
      </Centrado>
    );
  }
  if (!sesion.usuario) {
    // La US-238 pone aca el paso a la pantalla de inicio de sesion
    return (
      <Centrado>
        <p>Iniciá sesión para continuar.</p>
      </Centrado>
    );
  }
  return (
    <div className="flex">
      <MenuLateral />
      <div className="min-w-0 flex-1">
        <BarraSuperior sesion={sesion} />
        {children}
      </div>
    </div>
  );
}

function Centrado({ children }: { children: ReactNode }) {
  return <main className="flex min-h-dvh items-center justify-center p-6">{children}</main>;
}
