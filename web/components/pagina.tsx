import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

interface Props {
  titulo: string;
  /** Una linea de contexto debajo del titulo. */
  subtitulo?: string;
  /** Los botones de la pantalla, a la derecha del titulo. */
  acciones?: ReactNode;
  /** Sin animaciones, para las pantallas donde se escribe: ahi el movimiento molesta. */
  quieta?: boolean;
  children: ReactNode;
}

const CONTENIDO = "mx-auto max-w-[90rem] space-y-5 px-4 pb-10 sm:px-8";

/** El contenido de una pantalla interna: mismo titulo y mismos margenes en todas. */
export function Pagina({ titulo, subtitulo, acciones, quieta = false, children }: Props) {
  return (
    <main className={cn(CONTENIDO, "pt-4", !quieta && "cascada")}>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-2">
          <h1 className="cifra text-5xl text-balance sm:text-6xl">{titulo}</h1>
          {subtitulo && <p className="text-muted-foreground">{subtitulo}</p>}
        </div>
        {acciones && <div className="flex flex-wrap gap-2.5">{acciones}</div>}
      </div>
      {children}
    </main>
  );
}

/** Una pantalla que arranca con un estadio de lado a lado. El titulo va adentro de la portada. */
export function PaginaConPortada({ portada, children }: { portada: ReactNode; children: ReactNode }) {
  return (
    <main>
      {portada}
      <div className={cn(CONTENIDO, "cascada pt-6")}>{children}</div>
    </main>
  );
}
