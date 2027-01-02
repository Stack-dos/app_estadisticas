import Link from "next/link";

import { EscudoClub } from "@/components/escudo-club";
import { gano, Resultado } from "@/components/partidos/marcador";
import type { PartidoResumen } from "@/lib/api/partidos";
import { cantidad, decimal, textoFecha } from "@/lib/texto";

interface Props {
  /** Del mas viejo al mas nuevo, como vienen de la API. */
  partidos: readonly PartidoResumen[];
  club: string;
}

/** Racha, victorias y derrotas, y puntos a favor y en contra por partido. Cuenta los partidos que tienen resultado. */
export function ResumenClub({ partidos, club }: Props) {
  const jugados = partidos.flatMap((partido) => {
    const victoria = gano(partido, club);
    if (victoria === null) return [];
    const puntos = [partido.puntosLocal!, partido.puntosVisitante!];
    const [favor, contra] = partido.clubLocal === club ? puntos : puntos.toReversed();
    return [{ victoria, favor, contra }];
  });
  const ultimo = jugados.at(-1);
  if (!ultimo) return null;
  const corte = jugados.findLastIndex(({ victoria }) => victoria !== ultimo.victoria);
  const racha = jugados.length - 1 - corte; // sin corte es -1: la racha son todos
  const ganados = jugados.filter(({ victoria }) => victoria).length;
  const promedio = (lado: "favor" | "contra") => decimal(jugados.reduce((suma, uno) => suma + uno[lado], 0) / jugados.length);
  const datos = [
    ["Racha", cantidad(racha, ultimo.victoria ? "ganado" : "perdido")],
    ["Ganados y perdidos", `${ganados} - ${jugados.length - ganados}`],
    ["A favor por partido", promedio("favor")],
    ["En contra por partido", promedio("contra")],
  ];
  return (
    <dl aria-label="Resumen del club" className="grid gap-x-10 gap-y-3 rounded-xl bg-card px-6 py-4 sm:grid-cols-2 xl:grid-cols-4">
      {datos.map(([nombre, valor]) => (
        <div key={nombre} className="flex items-baseline justify-between gap-3">
          <dt className="text-muted-foreground">{nombre}</dt>
          <dd className="cifra text-3xl whitespace-nowrap">{valor}</dd>
        </div>
      ))}
    </dl>
  );
}

/** Los partidos antes del ultimo, del mas nuevo al mas viejo: rival, resultado y por cuanto. El puntaje propio va primero. */
export function PartidosAnteriores({ partidos, club }: Props) {
  const anteriores = partidos.slice(0, -1).slice(-5).toReversed(); // el ultimo ya esta arriba, en el estadio
  if (anteriores.length === 0) {
    return <p className="rounded-xl bg-card p-6 text-muted-foreground">Acá van a aparecer los partidos anteriores al último.</p>;
  }
  return (
    <ul aria-label="Partidos anteriores" className="divide-y rounded-xl bg-card px-6 py-3">
      {anteriores.map((partido) => {
        const local = partido.clubLocal === club;
        const rival = local ? partido.clubVisitante : partido.clubLocal;
        const puntos = [partido.puntosLocal ?? "—", partido.puntosVisitante ?? "—"];
        return (
          <li key={partido.idPartido} className="flex items-center gap-4 py-2.5">
            <EscudoClub nombre={rival} rival />
            <div className="min-w-0 flex-1 leading-tight">
              <Link
                href={`/partidos/ver?id=${partido.idPartido}`}
                className="rounded-sm font-bold underline-offset-4 outline-none hover:underline focus-visible:ring-3 focus-visible:ring-ring"
              >
                {rival}
              </Link>
              <p className="text-sm text-muted-foreground">
                {textoFecha(partido.fecha, { day: "2-digit", month: "2-digit", year: "numeric" })}, {local ? "local" : "visitante"}
              </p>
            </div>
            <p className="cifra text-3xl whitespace-nowrap">{(local ? puntos : puntos.toReversed()).join(" - ")}</p>
            <div className="w-28 text-right">
              <Resultado partido={partido} club={club} conDiferencia />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
