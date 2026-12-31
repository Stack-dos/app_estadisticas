import type { ReactNode } from "react";

interface Props {
  titulo: string;
  /** Una linea de contexto debajo del titulo. */
  subtitulo?: string;
  children: ReactNode;
}

/** El contenido de una pantalla interna: mismo titulo y mismos margenes en todas. */
export function Pagina({ titulo, subtitulo, children }: Props) {
  return (
    <main className="space-y-6 p-6">
      <div>
        <h1 className="text-2xl font-semibold">{titulo}</h1>
        {subtitulo && <p className="text-muted-foreground">{subtitulo}</p>}
      </div>
      {children}
    </main>
  );
}
