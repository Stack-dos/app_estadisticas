import { type ComponentProps, useId } from "react";

import { cn } from "@/lib/utils";

interface Props extends ComponentProps<"select"> {
  etiqueta: string;
  opciones: readonly { valor: string | number; texto: string }[];
  /** Lo que se ve sin nada elegido, por ejemplo "Todos". Su valor es "". */
  sinElegir?: string;
}

/** Una lista desplegable con su etiqueta. Es la del sistema: ya anda con el teclado y con lectores de pantalla. */
export function Selector({ etiqueta, opciones, sinElegir, className, ...select }: Props) {
  const id = useId();
  return (
    <div className={cn("space-y-2", className)}>
      <label htmlFor={id} className="block font-semibold">
        {etiqueta}
      </label>
      <select
        id={id}
        {...select}
        className="h-12 w-full min-w-0 rounded-xl border-2 border-input bg-card px-3 text-base transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 disabled:opacity-50 dark:bg-background"
      >
        {sinElegir !== undefined && <option value="">{sinElegir}</option>}
        {opciones.map(({ valor, texto }) => (
          <option key={valor} value={valor}>
            {texto}
          </option>
        ))}
      </select>
    </div>
  );
}
