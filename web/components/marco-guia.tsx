"use client";

import { ArrowLeft } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { BarraSuperior } from "@/components/barra-superior";
import { ConSesion } from "@/components/con-sesion";
import { Button } from "@/components/ui/button";

/** Lo que rodea a la guia. Se puede leer sin sesion: antes de crear la cuenta es cuando mas hace falta. */
export function MarcoGuia({ children }: { children: ReactNode }) {
  return (
    <ConSesion>
      {(sesion) => (
        <>
          {sesion.usuario ? (
            <BarraSuperior sesion={sesion} />
          ) : (
            <header className="px-4 pt-4 sm:px-8">
              <Button asChild variant="ghost">
                <Link href="/login">
                  <ArrowLeft aria-hidden />
                  Volver
                </Link>
              </Button>
            </header>
          )}
          {children}
        </>
      )}
    </ConSesion>
  );
}
