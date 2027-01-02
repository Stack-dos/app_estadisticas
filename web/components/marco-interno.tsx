"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { BarraSuperior } from "@/components/barra-superior";
import { ConSesion, Redirigir } from "@/components/con-sesion";
import { destinoDe } from "@/lib/destinos";

/** Lo que rodea a las pantallas internas. Sin sesion lleva al login, y sin club activo, a elegirlo si hace falta. */
export function MarcoInterno({ children }: { children: ReactNode }) {
  const pideClub = destinoDe(usePathname())?.conClub;
  return (
    <ConSesion>
      {(sesion) => {
        if (!sesion.usuario) return <Redirigir a="/login" />;
        if (pideClub && !sesion.club_activo) return <Redirigir a="/clubes" />;
        return (
          <>
            <BarraSuperior sesion={sesion} />
            {children}
          </>
        );
      }}
    </ConSesion>
  );
}
