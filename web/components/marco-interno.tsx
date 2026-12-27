"use client";

import type { ReactNode } from "react";

import { BarraSuperior } from "@/components/barra-superior";
import { ConSesion, Redirigir } from "@/components/con-sesion";

/** Lo que rodea a las pantallas internas. Sin una sesion abierta lleva al login. */
export function MarcoInterno({ children }: { children: ReactNode }) {
  return (
    <ConSesion>
      {(sesion) =>
        sesion.usuario ? (
          <>
            <BarraSuperior sesion={sesion} />
            {children}
          </>
        ) : (
          <Redirigir a="/login" />
        )
      }
    </ConSesion>
  );
}
