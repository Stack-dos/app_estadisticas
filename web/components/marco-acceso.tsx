"use client";

import type { ReactNode } from "react";

import { ConSesion, Redirigir } from "@/components/con-sesion";
import { Estadio } from "@/components/estadio";
import { Logo } from "@/components/logo";

/**
 * Lo que rodea al login y al registro. Con una sesion abierta lleva a Inicio: por eso esas pantallas solo inician la
 * sesion y no tienen que navegar.
 */
export function MarcoAcceso({ children }: { children: ReactNode }) {
  return (
    <ConSesion>
      {({ usuario }) =>
        usuario ? (
          <Redirigir a="/inicio" />
        ) : (
          <Estadio className="flex min-h-dvh items-center">
            <main className="flex w-full flex-wrap items-center justify-between gap-10 px-6 py-10 lg:px-[6%]">
              <div className="flex max-w-xl flex-[1_1_20rem] animate-entrada flex-col gap-4 rounded-3xl bg-background/70 p-8">
                <Logo className="text-2xl" />
                <p className="cifra text-5xl leading-none text-balance lg:text-7xl">
                  Los números de tu equipo, partido a partido
                </p>
              </div>
              <div className="w-full max-w-md animate-entrada rounded-3xl bg-card p-8">{children}</div>
            </main>
          </Estadio>
        )
      }
    </ConSesion>
  );
}
