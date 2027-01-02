import Link from "next/link";
import { useState } from "react";

import type { PartidoJugado } from "@/components/jugadores/historial";
import { Opciones } from "@/components/opciones";
import type { FilaBoxscore } from "@/lib/api/partidos";
import { decimal, textoFecha } from "@/lib/texto";
import { cn } from "@/lib/utils";

const RUBROS = [
  { valor: "puntos", texto: "Puntos" },
  { valor: "rebotesTotales", texto: "Rebotes" },
  { valor: "asistencias", texto: "Asistencias" },
] as const satisfies readonly { valor: keyof FilaBoxscore; texto: string }[];

/** Una barra por partido, del mas viejo al mas nuevo, con una linea en el promedio y el mejor en naranja. Cada barra abre su partido. */
export function PartidoAPartido({ partidos }: { partidos: readonly PartidoJugado[] }) {
  const [mirado, setMirado] = useState<PartidoJugado | null>(null);
  const [rubro, setRubro] = useState<(typeof RUBROS)[number]["valor"]>("puntos");
  const nombre = RUBROS.find(({ valor }) => valor === rubro)!.texto;
  const valores = partidos.map(({ fila }) => fila[rubro]);
  const maximo = Math.max(...valores, 1); // si no sumo en ningun partido no se divide por cero
  const promedio = valores.reduce((suma, valor) => suma + valor, 0) / valores.length;
  return (
    <section className="min-w-0 space-y-3 rounded-xl bg-card p-6">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1">
        <h2 className="text-xl font-extrabold">Partido a partido</h2>
        <Opciones nombre="Qué mostrar en el gráfico" opciones={RUBROS} elegida={rubro} alElegir={setRubro} />
      </div>
      {/* Al reves, para que si no entran todos se vean primero los mas nuevos */}
      <div className="flex flex-row-reverse overflow-x-auto p-1">
        <div className="relative min-w-fit flex-1">
          {/* Va primero para quedar atras: por encima tacharia los numeros */}
          <div
            aria-hidden
            className="pointer-events-none absolute inset-x-0 border-t-2 border-dashed border-foreground/50"
            style={{ bottom: `calc((100% - 1.5rem) * ${promedio / maximo})` }}
          />
          <ol aria-label={`${nombre} por partido`} className="relative flex h-52 gap-0.5" onMouseLeave={() => setMirado(null)}>
            {partidos.map((jugado, i) => (
              <li key={jugado.partido.idPartido} className="max-w-24 min-w-7 flex-1">
                <Link
                  href={`/partidos/ver?id=${jugado.partido.idPartido}`}
                  aria-label={`${jugado.partido.fecha}, contra ${jugado.rival}: ${jugado.fila[rubro]} ${nombre.toLowerCase()}`}
                  onMouseEnter={() => setMirado(jugado)}
                  onFocus={() => setMirado(jugado)}
                  onBlur={() => setMirado(null)}
                  className="group/barra flex h-full flex-col justify-end gap-1 rounded-md text-center outline-none focus-visible:ring-3 focus-visible:ring-ring"
                >
                  <span className="mx-auto bg-card px-1 text-sm leading-5 font-semibold tabular-nums">{jugado.fila[rubro]}</span>
                  {/* El numero ocupa 1.5rem arriba de la barra mas alta */}
                  <span
                    className={cn(
                      "mx-auto min-h-0.5 w-full max-w-12 animate-columna rounded-t-sm transition-opacity group-hover/barra:opacity-75",
                      jugado.fila[rubro] === maximo ? "bg-marca" : "bg-input",
                    )}
                    style={{ height: `calc((100% - 1.5rem) * ${jugado.fila[rubro] / maximo})`, animationDelay: `${i * 20}ms` }}
                  />
                </Link>
              </li>
            ))}
          </ol>
        </div>
      </div>
      <p aria-hidden className="text-sm text-muted-foreground tabular-nums">
        {mirado
          ? `${textoFecha(mirado.partido.fecha, { day: "numeric", month: "short", year: "numeric" })} · vs ${mirado.rival} · ${mirado.fila[rubro]} ${nombre.toLowerCase()}`
          : `Línea punteada: su promedio, ${decimal(promedio)}. En naranja, su mejor partido.`}
      </p>
    </section>
  );
}
