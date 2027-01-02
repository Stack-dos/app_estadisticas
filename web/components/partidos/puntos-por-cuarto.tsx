import { Plus } from "lucide-react";

import { leerEntero } from "@/components/planilla-boxscore/modelo";
import { Celda, moverConTeclado } from "@/components/planilla-boxscore/celda";
import { NombreClub } from "@/components/partidos/nombre-club";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Button } from "@/components/ui/button";
import type { Cuarto } from "@/lib/api/partidos";

/** Los de un partido sin prorroga. */
export const CUARTOS = 4;

/** 1 es "Q1" y 5, la primera prorroga, "PR1". */
export const etiquetaPeriodo = (numero: number) => (numero <= CUARTOS ? `Q${numero}` : `PR${numero - CUARTOS}`);

/** Lo escrito en cada periodo: `[primer equipo, segundo equipo]`. */
export type Periodos = readonly (readonly [string, string])[];

export const PERIODOS_VACIOS: Periodos = Array.from({ length: CUARTOS }, () => ["", ""] as const);

/**
 * Los puntos de cada periodo, o que esta mal. Sin ninguno cargado devuelve una lista vacia: son opcionales.
 *
 * `totales` son los puntos de cada equipo segun sus estadisticas: los cuartos tienen que sumar lo mismo.
 */
export function leerPeriodos(
  periodos: Periodos,
  equipos: readonly [string, string],
  totales: readonly [number, number],
): { pares: [number, number][] } | { error: string } {
  const cargados = periodos.map((par) => par.map((texto) => texto.trim()));
  const ultimo = cargados.findLastIndex((par) => par.some(Boolean));
  const pares: [number, number][] = [];
  for (const [i, par] of cargados.slice(0, ultimo + 1).entries()) {
    if (!par[0] || !par[1]) return { error: `Completá los puntos de los dos equipos en ${etiquetaPeriodo(i + 1)}.` };
    const [primero, segundo] = par.map(leerEntero);
    if (primero === null || segundo === null) {
      return { error: `Los puntos de ${etiquetaPeriodo(i + 1)} tienen que ser números enteros, sin signo.` };
    }
    pares.push([primero, segundo]);
  }
  for (const lado of pares.length ? ([0, 1] as const) : []) {
    const suma = pares.reduce((total, par) => total + par[lado], 0);
    if (suma !== totales[lado]) {
      return { error: `Los cuartos de ${equipos[lado]} suman ${suma} y el equipo tiene ${totales[lado]} puntos.` };
    }
  }
  return { pares };
}

interface Props {
  equipos: readonly [string, string];
  periodos: Periodos;
  alCambiar: (periodos: Periodos) => void;
}

/** Los casilleros de los puntos por cuarto. Son opcionales. */
export function PuntosPorCuarto({ equipos, periodos, alCambiar }: Props) {
  const cambiar = (periodo: number, lado: number, texto: string) =>
    alCambiar(
      periodos.map((par, i) => (i !== periodo ? par : lado === 0 ? ([texto, par[1]] as const) : ([par[0], texto] as const))),
    );
  return (
    <section className="space-y-3">
      <h2 className="text-xl font-extrabold">Puntos por cuarto (opcional)</h2>
      <p className="text-muted-foreground">
        Si dejás todos los casilleros vacíos, el partido se guarda sin parciales.
      </p>
      <div className="flex flex-wrap items-end gap-4">
        <div className="max-w-full overflow-x-auto rounded-xl bg-card p-3">
          <table aria-label="Puntos por cuarto" onKeyDown={moverConTeclado}>
            <thead>
              <tr className="text-sm text-muted-foreground">
                <td />
                {periodos.map((_, i) => (
                  <th key={i} scope="col" className="h-8 font-semibold">
                    {etiquetaPeriodo(i + 1)}
                  </th>
                ))}
                <th scope="col" className="px-3 font-semibold">
                  Total
                </th>
              </tr>
            </thead>
            <tbody>
              {equipos.map((equipo, lado) => (
                <tr key={lado}>
                  <th scope="row" className="pr-4 text-left font-semibold">
                    {equipo}
                  </th>
                  {periodos.map((par, i) => (
                    <td key={i} className="p-0.5">
                      <Celda
                        aria-label={`${equipo}, ${etiquetaPeriodo(i + 1)}`}
                        value={par[lado]}
                        alCambiar={(texto) => cambiar(i, lado, texto)}
                      />
                    </td>
                  ))}
                  <td className="text-center font-extrabold tabular-nums">
                    {periodos.reduce((total, par) => total + (leerEntero(par[lado]) ?? 0), 0)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Button variant="ghost" onClick={() => alCambiar([...periodos, ["", ""]])}>
          <Plus aria-hidden />
          Agregar prórroga
        </Button>
      </div>
    </section>
  );
}

interface TablaCuartosProps {
  cuartos: readonly Cuarto[];
  /** En el orden en que se muestran: `[id, nombre]`. */
  equipos: readonly [number, string][];
  /** El club activo, el que va en naranja. */
  idPropio: number;
}

/** Los cuartos ya guardados, para leer. */
export function TablaCuartos({ cuartos, equipos, idPropio }: TablaCuartosProps) {
  const periodos = Array.from({ length: Math.max(0, ...cuartos.map((c) => c.nroCuarto)) }, (_, i) => i + 1);
  const de = (idClub: number, numero: number) =>
    cuartos.find((cuarto) => cuarto.idClub === idClub && cuarto.nroCuarto === numero)?.puntos;
  const columnas: Columna<[number, string]>[] = [
    { titulo: "Equipo", celda: ([id, nombre]) => <NombreClub nombre={nombre} propio={id === idPropio} /> },
    ...periodos.map((numero) => ({
      titulo: etiquetaPeriodo(numero),
      celda: ([idClub]: [number, string]) => de(idClub, numero) ?? "—",
      numerica: true,
    })),
    {
      titulo: "Total",
      celda: ([idClub]) => (
        <span className="font-extrabold">{periodos.reduce((suma, numero) => suma + (de(idClub, numero) ?? 0), 0)}</span>
      ),
      numerica: true,
    },
  ];
  return (
    <TablaDatos
      nombre="Puntos por cuarto"
      columnas={columnas}
      filas={equipos}
      clave={([idClub]) => idClub}
      vacio={{ mensaje: "Sin parciales cargados." }}
    />
  );
}
