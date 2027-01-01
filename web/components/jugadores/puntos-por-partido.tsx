import Link from "next/link";
import { useState } from "react";

import type { PartidoJugado } from "@/components/jugadores/historial";
import { decimal, textoFecha } from "@/lib/texto";

/** Una barra por partido, del mas viejo al mas nuevo, y una linea en el promedio. Cada barra abre su partido. */
export function PuntosPorPartido({ partidos }: { partidos: readonly PartidoJugado[] }) {
  const [mirado, setMirado] = useState<PartidoJugado | null>(null);
  const puntos = partidos.map(({ fila }) => fila.puntos);
  const maximo = Math.max(...puntos, 1); // sin puntos en ningun partido no se divide por cero
  const promedio = puntos.reduce((suma, valor) => suma + valor, 0) / puntos.length;
  return (
    <section className="space-y-3 rounded-xl bg-card p-6">
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <h2 className="text-xl font-extrabold">Puntos por partido</h2>
        <p aria-hidden className="text-muted-foreground tabular-nums">
          {mirado
            ? `${textoFecha(mirado.partido.fecha, { day: "numeric", month: "short" })} · vs ${mirado.rival} · ${mirado.fila.puntos} PTS`
            : `La línea marca el promedio: ${decimal(promedio)}`}
        </p>
      </div>
      <div className="overflow-x-auto p-1">
        <div className="relative min-w-fit">
          {/* Va primero para quedar atras: por encima tacharia los numeros */}
          <div
            aria-hidden
            className="pointer-events-none absolute inset-x-0 border-t-2 border-dashed border-foreground/50"
            style={{ bottom: `calc((100% - 1.5rem) * ${promedio / maximo})` }}
          />
          <ol aria-label="Puntos por partido" className="relative flex h-52 gap-0.5" onMouseLeave={() => setMirado(null)}>
            {partidos.map((jugado, i) => (
              <li key={jugado.partido.idPartido} className="max-w-16 min-w-7 flex-1">
                <Link
                  href={`/partidos/ver?id=${jugado.partido.idPartido}`}
                  aria-label={`${jugado.partido.fecha}, contra ${jugado.rival}: ${jugado.fila.puntos} puntos`}
                  onMouseEnter={() => setMirado(jugado)}
                  onFocus={() => setMirado(jugado)}
                  onBlur={() => setMirado(null)}
                  className="group/barra flex h-full flex-col justify-end gap-1 rounded-md text-center outline-none focus-visible:ring-3 focus-visible:ring-ring"
                >
                  <span className="mx-auto bg-card px-1 text-sm leading-5 font-semibold tabular-nums">{jugado.fila.puntos}</span>
                  {/* El numero ocupa 1.5rem arriba de la barra mas alta */}
                  <span
                    className="mx-auto min-h-0.5 w-full max-w-6 animate-columna rounded-t-sm bg-marca transition-opacity group-hover/barra:opacity-75"
                    style={{ height: `calc((100% - 1.5rem) * ${jugado.fila.puntos / maximo})`, animationDelay: `${i * 20}ms` }}
                  />
                </Link>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </section>
  );
}
