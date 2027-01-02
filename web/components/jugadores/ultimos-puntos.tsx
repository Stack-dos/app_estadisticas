import { cn } from "@/lib/utils";

interface Props {
  /** Del mas viejo al mas nuevo. */
  puntos: readonly number[];
  /** El puntaje de la barra mas alta. Es el mismo en todas las filas: asi se comparan entre si. */
  maximo: number;
}

/** Los puntos de los ultimos partidos, en barras chicas. El ultimo va en naranja. */
export function UltimosPuntos({ puntos, maximo }: Props) {
  return (
    <div className="flex h-8 items-end gap-1" title={`Puntos: ${puntos.join(", ")}`}>
      <span className="sr-only">{puntos.join(", ")}</span>
      {puntos.map((valor, i) => (
        <span
          key={i}
          aria-hidden
          className={cn("min-h-0.5 w-4 rounded-t-[3px]", i === puntos.length - 1 ? "bg-marca" : "bg-input")}
          style={{ height: `${maximo ? (valor / maximo) * 100 : 0}%` }}
        />
      ))}
    </div>
  );
}
