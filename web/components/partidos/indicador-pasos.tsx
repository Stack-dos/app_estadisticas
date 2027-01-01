import { Check } from "lucide-react";

import { cn } from "@/lib/utils";

const PASOS = ["Datos del partido", "Boxscore", "Confirmar"];

/** En que paso del asistente se esta. */
export function IndicadorPasos({ actual }: { actual: number }) {
  return (
    <ol aria-label="Pasos" className="flex flex-wrap gap-x-8 gap-y-2">
      {PASOS.map((nombre, i) => (
        <li
          key={nombre}
          aria-current={i === actual ? "step" : undefined}
          className={cn("flex items-center gap-2.5", i === actual ? "font-bold" : "text-muted-foreground")}
        >
          <span
            className={cn(
              "flex size-8 items-center justify-center rounded-full border-2 text-sm font-bold",
              i <= actual ? "border-primary" : "border-input",
              i < actual && "bg-primary text-primary-foreground",
            )}
          >
            {i < actual ? <Check aria-label="Listo" className="size-4" /> : i + 1}
          </span>
          {nombre}
        </li>
      ))}
    </ol>
  );
}
