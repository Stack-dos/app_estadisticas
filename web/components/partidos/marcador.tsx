import type { ReactNode } from "react";

import { EscudoClub } from "@/components/escudo-club";
import { Estadio } from "@/components/estadio";
import { NumeroTablero } from "@/components/numero-tablero";
import { CUARTOS } from "@/components/partidos/puntos-por-cuarto";
import type { Partido, PartidoResumen } from "@/lib/api/partidos";
import { textoFecha } from "@/lib/texto";
import { cn } from "@/lib/utils";

/** Si ese club gano. `null` si falta el resultado o no jugo este partido. Los nombres de club no se repiten. */
export function gano(partido: PartidoResumen, club: string): boolean | null {
  const { clubLocal, clubVisitante, puntosLocal, puntosVisitante } = partido;
  if (puntosLocal == null || puntosVisitante == null) return null;
  if (club !== clubLocal && club !== clubVisitante) return null;
  return puntosLocal > puntosVisitante === (club === clubLocal);
}

const diferencia = ({ puntosLocal, puntosVisitante }: PartidoResumen) => Math.abs(puntosLocal! - puntosVisitante!);

/** "Victoria" o "Derrota". Va escrito: el color solo no alcanza para distinguirlos. */
export function Resultado({ partido, club, conDiferencia }: { partido: PartidoResumen; club: string; conDiferencia?: boolean }) {
  const resultado = gano(partido, club);
  if (resultado === null) return null;
  return (
    <span
      className={cn(
        "inline-block rounded-full px-3 py-1 text-sm font-bold",
        resultado ? "bg-exito text-exito-foreground" : "bg-destructive/20 text-destructive",
      )}
    >
      {resultado ? "Victoria" : "Derrota"}
      {conDiferencia && ` ${resultado ? "+" : "−"}${diferencia(partido)}`}
    </span>
  );
}

/** "Victoria por 13", o `null` si ese club no jugo o falta el resultado. */
export function textoResultado(partido: PartidoResumen, club: string): string | null {
  const resultado = gano(partido, club);
  if (resultado === null) return null;
  return `${resultado ? "Victoria" : "Derrota"} por ${diferencia(partido)}`;
}

interface MarcadorProps {
  partido: PartidoResumen;
  /** El club activo: va en naranja, y el otro en lila. */
  club: string;
  titulo: ReactNode;
  acciones: ReactNode;
  /** De donde salen los cuartos. Sin el, o sin cuartos cargados, no se muestran. */
  completo?: Partido;
  /** El de la pantalla del partido, mas alto que el de Inicio. */
  grande?: boolean;
}

/** El partido en el estadio, de lado a lado y por detras de la barra: resultado, cuartos y acciones. */
export function Marcador({ partido, club, titulo, acciones, completo, grande = false }: MarcadorProps) {
  const { clubLocal, clubVisitante, puntosLocal, puntosVisitante } = partido;
  const datos = [
    textoFecha(partido.fecha, { day: "2-digit", month: "2-digit", year: "numeric" }),
    `${partido.competencia} ${partido.anioCompetencia}`,
    partido.categoria,
    partido.estadio,
  ];
  const equipo = (nombre: string, condicion: string) => (
    <div className="min-w-0 space-y-1 last:justify-items-end last:text-right sm:grid">
      <EscudoClub nombre={nombre} rival={nombre !== club} className="mb-2 h-12 sm:h-15" />
      <p className="font-extrabold text-balance sm:text-2xl">{nombre}</p>
      <p className="text-foreground/80">{condicion}</p>
    </div>
  );
  const puntos = (nombre: string, valor: number | null | undefined) => (
    <span className={nombre === club ? "text-marca" : "text-rival"}>
      {valor == null ? "—" : <NumeroTablero valor={valor} />}
    </span>
  );
  return (
    <Estadio trasLaBarra>
      <div
        className={cn(
          "mx-auto flex max-w-[90rem] flex-col justify-between gap-6 px-4 pt-2 pb-7 sm:px-8",
          grande ? "min-h-98" : "min-h-82",
        )}
      >
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1">
            <h1 className="text-2xl font-extrabold text-balance">{titulo}</h1>
            <p className="text-foreground/80">{datos.filter(Boolean).join(" · ")}</p>
          </div>
          <div className="flex flex-wrap gap-2.5">{acciones}</div>
        </div>
        <div className="grid grid-cols-[1fr_auto_1fr] items-center gap-3 sm:gap-6">
          {equipo(clubLocal, "Local")}
          <p
            className={cn(
              "cifra flex gap-4 text-6xl leading-none sm:gap-12 sm:text-8xl",
              grande ? "lg:text-[13rem]" : "lg:text-[9.5rem]",
            )}
          >
            {puntos(clubLocal, puntosLocal)} {puntos(clubVisitante, puntosVisitante)}
          </p>
          {equipo(clubVisitante, "Visitante")}
        </div>
        {completo && <Cuartos partido={completo} nombres={[clubLocal, clubVisitante]} club={club} />}
      </div>
    </Estadio>
  );
}

/** Los cuartos adentro del estadio. El que lo gano va en su color. */
function Cuartos({ partido, nombres, club }: { partido: Partido; nombres: [string, string]; club: string }) {
  const cuartos = partido.cuartos ?? [];
  const periodos = [...new Set(cuartos.map(({ nroCuarto }) => nroCuarto))].sort((a, b) => a - b);
  if (periodos.length === 0) return null;
  const de = (idClub: number, numero: number) =>
    cuartos.find((cuarto) => cuarto.idClub === idClub && cuarto.nroCuarto === numero)?.puntos;
  const color = (nombre: string, suyos = 0, otros = 0) =>
    suyos > otros && (nombre === club ? "text-marca-texto" : "text-rival");
  return (
    <ul aria-label="Puntos por cuarto" className="grid grid-cols-[repeat(auto-fit,minmax(10rem,1fr))] gap-2.5">
      {periodos.map((numero) => {
        const local = de(partido.idClubLocal, numero);
        const visitante = de(partido.idClubVisitante, numero);
        return (
          <li key={numero} className="flex items-baseline justify-between gap-3 rounded-xl bg-background/80 px-4 py-2.5">
            <span>{numero <= CUARTOS ? `Cuarto ${numero}` : `Prórroga ${numero - CUARTOS}`}</span>{" "}
            <span className="cifra text-3xl">
              <span className={cn(color(nombres[0], local, visitante))}>{local ?? "—"}</span>
              <span className="text-muted-foreground"> - </span>
              <span className={cn(color(nombres[1], visitante, local))}>{visitante ?? "—"}</span>
            </span>
          </li>
        );
      })}
    </ul>
  );
}
