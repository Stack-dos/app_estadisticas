import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** Donde se prende cada flash de la tribuna, en porcentaje del dibujo. Salen de a uno. */
const FLASHES = [
  { left: "16%", top: "24%" },
  { left: "33%", top: "46%" },
  { left: "68%", top: "45%" },
  { left: "83%", top: "21%" },
  { left: "59%", top: "49%" },
];

/**
 * El estadio desenfocado, de fondo. Lo de adentro queda en modo oscuro aunque la app este en claro: el dibujo es
 * siempre de noche.
 *
 * El dibujo es un archivo aparte (`public/estadio.svg`) y no codigo: el navegador lo desenfoca una sola vez y la
 * animacion solo mueve la imagen.
 */
export function Estadio({ className, children }: { className?: string; children: ReactNode }) {
  return (
    <div className={cn("dark relative isolate overflow-hidden bg-background text-foreground", className)}>
      <div aria-hidden className="absolute inset-0 -z-10">
        <div className="absolute -inset-[4%] animate-camara bg-[url(/estadio.svg)] bg-cover bg-center">
          {FLASHES.map((lugar, i) => (
            <span
              key={lugar.left}
              className="absolute size-4 animate-flash rounded-full bg-white opacity-0 blur-[3px]"
              style={{ ...lugar, animationDelay: `${i * 1.6}s` }}
            />
          ))}
        </div>
        <div className="absolute inset-0 bg-background/45" />
      </div>
      {children}
    </div>
  );
}
