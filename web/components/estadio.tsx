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

interface Props {
  className?: string;
  /** Sube por detras de la barra de arriba, que queda transparente hasta que se baja. Va primero en la pantalla. */
  trasLaBarra?: boolean;
  children: ReactNode;
}

/**
 * El estadio desenfocado, de fondo. Lo de adentro queda en modo oscuro aunque la app este en claro: el dibujo es
 * siempre de noche.
 *
 * El dibujo es un archivo aparte (`public/estadio.svg`) y no codigo: el navegador lo desenfoca una sola vez y la
 * animacion solo mueve la imagen.
 */
export function Estadio({ className, trasLaBarra = false, children }: Props) {
  return (
    <div data-tras-la-barra={trasLaBarra || undefined} className={cn("dark relative isolate text-foreground", className)}>
      <div
        aria-hidden
        // Hacia arriba sobra dibujo, y queda fuera de la pagina: la barra mide mas cuando el menu baja de renglon
        className={cn(
          "absolute inset-0 -z-10 overflow-hidden rounded-[inherit] bg-background",
          trasLaBarra && "-top-60 lg:-top-24",
        )}
      >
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
        {/* Mas oscuro arriba, donde van el menu y el titulo: la tribuna tiene muchos puntos claros */}
        {trasLaBarra && <div className="absolute inset-0 bg-linear-to-b from-background/80 to-transparent to-60%" />}
      </div>
      {children}
    </div>
  );
}
