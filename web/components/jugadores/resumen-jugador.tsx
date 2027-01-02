import Link from "next/link";
import type { ReactNode } from "react";

import type { PartidoJugado } from "@/components/jugadores/historial";
import { sumar } from "@/components/jugadores/numeros-jugador";
import { gano } from "@/components/partidos/marcador";
import type { FilaBoxscore } from "@/lib/api/partidos";
import { textoMinutos } from "@/lib/minutos";
import { cantidad, decimal, textoFecha } from "@/lib/texto";

interface Props {
  /** Los de la temporada elegida, del mas viejo al mas nuevo. Nunca vacio. */
  partidos: readonly PartidoJugado[];
}

const Tarjeta = ({ titulo, children }: { titulo: string; children: ReactNode }) => (
  <section className="min-w-0 space-y-4 rounded-xl bg-card p-6">
    <h2 className="text-xl font-extrabold">{titulo}</h2>
    {children}
  </section>
);

const promedio = (partidos: readonly PartidoJugado[], dato: (fila: FilaBoxscore) => number) =>
  sumar(partidos.map(({ fila }) => fila), dato) / partidos.length;

const MARCAS: [string, (fila: FilaBoxscore) => number][] = [
  ["Puntos", (f) => f.puntos],
  ["Rebotes", (f) => f.rebotesTotales],
  ["Asistencias", (f) => f.asistencias],
];

/** Lo maximo que hizo en un partido, y contra quien. Si lo repitio, el mas reciente. */
export function MejoresMarcas({ partidos }: Props) {
  const marcas = MARCAS.flatMap(([nombre, dato]) => {
    const maximo = Math.max(...partidos.map(({ fila }) => dato(fila)));
    return maximo > 0 ? [{ nombre, maximo, ...partidos.findLast(({ fila }) => dato(fila) === maximo)! }] : [];
  });
  return (
    <Tarjeta titulo="Sus mejores marcas">
      {marcas.length === 0 && <p className="text-muted-foreground">Todavía no sumó puntos, rebotes ni asistencias.</p>}
      <ul className="divide-y">
        {marcas.map(({ nombre, maximo, partido, rival }) => (
          <li key={nombre} className="flex items-center gap-5 py-4">
            <span className="cifra w-16 text-5xl">{maximo}</span>{" "}
            <div className="min-w-0 leading-snug">
              <p className="font-bold">{nombre}</p>
              <p className="text-muted-foreground">
                contra{" "}
                <Link
                  href={`/partidos/ver?id=${partido.idPartido}`}
                  className="rounded-sm font-semibold underline underline-offset-4 outline-none focus-visible:ring-3 focus-visible:ring-ring"
                >
                  {rival}
                </Link>
                , {textoFecha(partido.fecha, { day: "2-digit", month: "2-digit", year: "numeric" })}
              </p>
            </div>
          </li>
        ))}
      </ul>
    </Tarjeta>
  );
}

/** Sus puntos por partido de local y de visitante, y cuando su equipo gana y pierde. */
export function CuandoAnota({ partidos }: Props) {
  const esLocal = ({ partido, fila }: PartidoJugado) => partido.clubLocal === fila.nombreClub;
  const resultado = ({ partido, fila }: PartidoJugado) => gano(partido, fila.nombreClub); // `null` no entra en ninguno
  const grupos = [
    { nombre: "De local", suyos: partidos.filter(esLocal) },
    { nombre: "De visitante", suyos: partidos.filter((uno) => !esLocal(uno)) },
    { nombre: "Cuando ganan", suyos: partidos.filter((uno) => resultado(uno) === true) },
    { nombre: "Cuando pierden", suyos: partidos.filter((uno) => resultado(uno) === false) },
  ]
    .filter(({ suyos }) => suyos.length > 0)
    .map(({ nombre, suyos }) => ({ nombre, jugados: suyos.length, puntos: promedio(suyos, (f) => f.puntos) }));
  const maximo = Math.max(...grupos.map(({ puntos }) => puntos));
  return (
    <Tarjeta titulo="Cuándo anota más (puntos por partido)">
      <ul aria-label="Cuándo anota más" className="space-y-3.5">
        {grupos.map(({ nombre, jugados, puntos }) => (
          <li key={nombre} className="flex items-center gap-4">
            <div className="w-36 shrink-0 leading-tight">
              <p>{nombre}</p>
              <p className="text-sm text-muted-foreground">{cantidad(jugados, "partido")}</p>
            </div>{" "}
            <div aria-hidden className="h-3 flex-1 overflow-hidden rounded-r-md bg-muted">
              <div
                className="h-full animate-barra rounded-r-md bg-input"
                style={{ width: `${maximo ? (puntos / maximo) * 100 : 0}%` }}
              />
            </div>{" "}
            <b className="cifra w-16 text-right text-3xl">{decimal(puntos)}</b>
          </li>
        ))}
      </ul>
    </Tarjeta>
  );
}

const ULTIMOS = 3;

/** Que parte de los puntos del equipo hizo, cuanto juega y si viene mejor o peor que su promedio. */
export function PesoEnElEquipo({ partidos }: Props) {
  // Solo los partidos en los que jugo: los demas no dicen nada de el
  const conPuntaje = partidos.flatMap(({ partido, fila }) => {
    const equipo = partido.clubLocal === fila.nombreClub ? partido.puntosLocal : partido.puntosVisitante;
    return equipo == null ? [] : [{ equipo, suyos: fila.puntos }];
  });
  const total = (dato: "equipo" | "suyos") => conPuntaje.reduce((suma, uno) => suma + uno[dato], 0);
  const datos = [["Minutos por partido", textoMinutos(promedio(partidos, (f) => f.minutosJugados))]];
  if (total("equipo") > 0) {
    datos.unshift(["Parte de los puntos del equipo", `${decimal((total("suyos") / total("equipo")) * 100)} %`]);
  }
  if (partidos.length > ULTIMOS) {
    const puntos = (f: FilaBoxscore) => f.puntos;
    const diferencia = Math.round((promedio(partidos.slice(-ULTIMOS), puntos) - promedio(partidos, puntos)) * 10) / 10;
    const signo = diferencia > 0 ? "+" : diferencia < 0 ? "−" : "";
    datos.push([`Puntos en los últimos ${ULTIMOS}, contra su promedio`, signo + decimal(Math.abs(diferencia))]);
  }
  return (
    <Tarjeta titulo="Su peso en el equipo">
      <dl aria-label="Su peso en el equipo" className="divide-y">
        {datos.map(([nombre, valor]) => (
          <div key={nombre} className="flex items-center justify-between gap-4 py-3">
            <dt>{nombre}</dt>
            <dd className="cifra text-3xl whitespace-nowrap">{valor}</dd>
          </div>
        ))}
      </dl>
    </Tarjeta>
  );
}
