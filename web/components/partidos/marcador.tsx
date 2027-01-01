import { EscudoClub } from "@/components/escudo-club";
import { Estadio } from "@/components/estadio";
import { NumeroTablero } from "@/components/numero-tablero";
import type { PartidoResumen } from "@/lib/api/partidos";
import { cn } from "@/lib/utils";

/** Si ese club gano. `null` si falta el resultado o no jugo este partido. Los nombres de club no se repiten. */
export function gano(partido: PartidoResumen, club: string): boolean | null {
  const { clubLocal, clubVisitante, puntosLocal, puntosVisitante } = partido;
  if (puntosLocal == null || puntosVisitante == null) return null;
  if (club !== clubLocal && club !== clubVisitante) return null;
  return puntosLocal > puntosVisitante === (club === clubLocal);
}

/** "Victoria" o "Derrota". Va escrito: el color solo no alcanza para distinguirlos. */
export function Resultado({ partido, club }: { partido: PartidoResumen; club: string }) {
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
    </span>
  );
}

/** El tablero de un partido: naranja el club propio y lila el otro. */
export function Marcador({ partido, club }: { partido: PartidoResumen; club: string }) {
  const lado = (nombre: string, puntos: number | null | undefined, condicion: string, derecha: boolean) => (
    <div className={cn("flex items-center justify-end gap-3 sm:gap-5", derecha && "flex-row-reverse")}>
      <div className={cn("min-w-0 space-y-1", derecha ? "text-left" : "text-right")}>
        <p className="font-extrabold text-balance sm:text-xl">{nombre}</p>
        <p className="text-sm text-muted-foreground">{condicion}</p>
      </div>
      <EscudoClub nombre={nombre} rival={nombre !== club} className="hidden h-14 sm:block" />
      <p className={cn("cifra text-6xl sm:text-8xl", nombre === club ? "text-marca-texto" : "text-rival")}>
        {puntos == null ? "—" : <NumeroTablero valor={puntos} />}
      </p>
    </div>
  );
  return (
    <Estadio className="rounded-xl px-4 py-8">
      <div className="grid grid-cols-2 items-center gap-6 sm:gap-10">
        {lado(partido.clubLocal, partido.puntosLocal, "Local", false)}
        {lado(partido.clubVisitante, partido.puntosVisitante, "Visitante", true)}
      </div>
      <div className="mt-4 text-center">
        <Resultado partido={partido} club={club} />
      </div>
    </Estadio>
  );
}
