import type { ComponentProps, KeyboardEvent } from "react";

import { cn } from "@/lib/utils";

/** El `id` de una celda: con el se la encuentra para llevar el foco al primer error. */
export const idCelda = (planilla: string, clave: string, campo: string) => `${planilla}-${clave}-${campo}`;

interface Props extends Omit<ComponentProps<"input">, "onChange"> {
  alCambiar: (texto: string) => void;
  /** Que tiene mal. Se ve en rojo y se lee al pasar el mouse. */
  error?: string;
}

/** Una celda para escribir. Al llegar queda seleccionada: lo que se tipea reemplaza a lo que habia, como en Excel. */
export function Celda({ alCambiar, error, className, ...input }: Props) {
  return (
    <input
      inputMode="numeric"
      autoComplete="off"
      {...input}
      aria-invalid={error ? true : undefined}
      title={error ?? input.title}
      onFocus={(evento) => evento.target.select()}
      onChange={(evento) => alCambiar(evento.target.value)}
      className={cn(
        "h-10 w-12 rounded-md border border-input/50 bg-transparent px-1 text-center tabular-nums outline-none",
        "focus:border-ring focus:ring-2 focus:ring-ring read-only:border-transparent",
        "aria-invalid:border-2 aria-invalid:border-destructive aria-invalid:bg-destructive/15",
        className,
      )}
    />
  );
}

/**
 * Moverse por la planilla con el teclado: Enter y las flechas pasan a la celda de al lado. Tab ya lo hace el navegador.
 * Se escucha una sola vez, en la tabla: el teclado de cada celda "sube" hasta aca.
 */
export function moverConTeclado(evento: KeyboardEvent<HTMLTableElement>) {
  const entrada = evento.target;
  if (!(entrada instanceof HTMLInputElement)) return;
  const celda = entrada.closest("td, th") as HTMLTableCellElement | null;
  const fila = celda?.parentElement as HTMLTableRowElement | null | undefined;
  if (!celda || !fila) return;

  const paso = { ArrowUp: [-1, 0], ArrowDown: [1, 0], ArrowLeft: [0, -1], ArrowRight: [0, 1] }[evento.key];
  const [enFilas, enColumnas] = evento.key === "Enter" ? [evento.shiftKey ? -1 : 1, 0] : (paso ?? [0, 0]);
  if (!enFilas && !enColumnas) return;
  // En un nombre, izquierda y derecha mueven el cursor entre las letras
  if (enColumnas && entrada.dataset.texto !== undefined) return;
  evento.preventDefault();

  const filas = [...evento.currentTarget.tBodies[0].rows];
  if (enFilas) {
    const destino = filas[filas.indexOf(fila) + enFilas]?.cells[celda.cellIndex];
    // Una fila a mano tiene dos campos en la primera celda (nombre y apellido): se mantiene cual
    const lugar = [...celda.querySelectorAll("input")].indexOf(entrada);
    const entradas = destino?.querySelectorAll("input");
    (entradas?.[lugar] ?? entradas?.[0])?.focus();
    return;
  }
  const entradas = [...fila.querySelectorAll("input")];
  entradas[entradas.indexOf(entrada) + enColumnas]?.focus();
}
