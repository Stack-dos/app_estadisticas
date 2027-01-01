import type { Lider } from "@/lib/api/partidos";

interface Barra {
  nombre: string;
  parte: number;
  total: number;
  /** De donde sale el porcentaje, para leerlo al lado: "587 de 1493". */
  detalle: string;
}

/** Barras de 0 a 100 %. Cada una lleva su numero escrito: el largo solo no alcanza para leerlo. */
function Barras({ titulo, barras }: { titulo: string; barras: readonly Barra[] }) {
  return (
    <section className="space-y-4 rounded-xl bg-card p-6">
      <h3 className="font-bold">{titulo}</h3>
      <ul aria-label={titulo} className="space-y-4">
        {barras.map(({ nombre, parte, total, detalle }, i) => {
          const porcentaje = total ? Math.round((parte / total) * 100) : 0;
          return (
            <li key={nombre} className="space-y-1.5">
              <p className="flex items-baseline gap-2">
                {nombre} <span className="text-sm text-muted-foreground tabular-nums">{detalle}</span>{" "}
                <b className="ml-auto tabular-nums">{porcentaje}%</b>
              </p>
              <div aria-hidden className="h-4 overflow-hidden rounded-r-md bg-muted">
                <div
                  className="h-full animate-barra rounded-r-md bg-marca"
                  style={{ width: `${porcentaje}%`, animationDelay: `${i * 70}ms` }}
                />
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/** Lo que hace falta saber de cada fila: sirven las de un club (una por jugador) y las de un jugador (una por partido). */
type Tiros = Pick<Lider, "puntos" | "t2c" | "t2l" | "t3c" | "t3l" | "t1c" | "t1l">;

/** Como se tira y con que se hacen los puntos, sumando todas las filas. */
export function GraficosTiro({ filas }: { filas: readonly Tiros[] }) {
  const suma = (valor: (fila: Tiros) => number) => filas.reduce((total, fila) => total + valor(fila), 0);
  const tiros = [
    { nombre: "Dobles", vale: 2, convertidos: suma((l) => l.t2c), lanzados: suma((l) => l.t2l) },
    { nombre: "Triples", vale: 3, convertidos: suma((l) => l.t3c), lanzados: suma((l) => l.t3l) },
    { nombre: "Libres", vale: 1, convertidos: suma((l) => l.t1c), lanzados: suma((l) => l.t1l) },
  ];
  const puntos = suma((l) => l.puntos);
  return (
    <div className="grid gap-4 md:grid-cols-2">
      <Barras
        titulo="Porcentaje de tiro"
        barras={tiros.map(({ nombre, convertidos, lanzados }) => ({
          nombre,
          parte: convertidos,
          total: lanzados,
          detalle: `${convertidos} de ${lanzados}`,
        }))}
      />
      <Barras
        titulo="De dónde salen los puntos"
        barras={tiros.map(({ nombre, vale, convertidos }) => ({
          nombre,
          parte: convertidos * vale,
          total: puntos,
          detalle: `${convertidos * vale} de ${puntos}`,
        }))}
      />
    </div>
  );
}
