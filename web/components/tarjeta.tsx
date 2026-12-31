import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

/** Un bloque de contenido con su titulo. */
export function Tarjeta({ titulo, className, children }: { titulo: string; className?: string; children: ReactNode }) {
  return (
    <section className={cn("space-y-4 rounded-xl bg-card p-6", className)}>
      <h2 className="text-xl font-extrabold">{titulo}</h2>
      {children}
    </section>
  );
}
