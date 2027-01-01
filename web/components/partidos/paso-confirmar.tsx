import { TablaCuartos } from "@/components/partidos/puntos-por-cuarto";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import type { Club } from "@/lib/api/clubes";
import type { CargaPartido } from "@/lib/api/partidos";

interface Equipo {
  nombre: string;
  puntos: number;
  /** `null` si se cargaron solo sus totales. */
  jugadores: number | null;
}

/** Lo que se va a guardar, armado al terminar el paso 2. */
export interface Confirmacion {
  carga: CargaPartido;
  avisos: string[];
  torneo: string;
  /** `[tu equipo, el rival]`. */
  equipos: [Equipo, Equipo];
}

type Fila = Equipo & { condicion: string };

const COLUMNAS: Columna<Fila>[] = [
  { titulo: "Equipo", celda: (fila) => <span className="font-bold">{fila.nombre}</span> },
  { titulo: "Condición", celda: (fila) => fila.condicion },
  { titulo: "Jugadores cargados", celda: (fila) => fila.jugadores ?? "Solo totales", numerica: true },
  { titulo: "Puntos", celda: (fila) => <span className="font-extrabold">{fila.puntos}</span>, numerica: true },
];

/** Paso 3: el resumen de lo que se va a guardar, con los avisos a la vista. */
export function PasoConfirmar({ confirmacion, club }: { confirmacion: Confirmacion; club: Club }) {
  const { carga, avisos, torneo, equipos } = confirmacion;
  const { partido } = carga;
  const deLocal = partido.idClubLocal === club.idClub;
  const [local, visitante] = deLocal ? equipos : equipos.toReversed();
  const filas = [
    { ...local, condicion: "Local" },
    { ...visitante, condicion: "Visitante" },
  ];
  return (
    <section className="space-y-5">
      <div className="space-y-1">
        <h2 className="text-3xl font-extrabold">
          {local.nombre} {local.puntos} - {visitante.puntos} {visitante.nombre}
        </h2>
        <p className="text-muted-foreground">{[partido.fecha, torneo, partido.estadio].filter(Boolean).join(" · ")}</p>
      </div>
      {avisos.map((aviso) => (
        <p key={aviso} className="rounded-xl bg-aviso px-5 py-4 font-medium text-aviso-foreground">
          {aviso}
        </p>
      ))}
      {carga.nombre_rival_nuevo && (
        <p className="rounded-xl bg-card px-5 py-4">
          «{carga.nombre_rival_nuevo}» no existe todavía: se crea como club rival al guardar.
        </p>
      )}
      <TablaDatos
        nombre="Resumen"
        columnas={COLUMNAS}
        filas={filas}
        clave={(fila) => fila.condicion}
        vacio={{ mensaje: "" }}
      />
      {partido.cuartos && partido.cuartos.length > 0 && (
        <TablaCuartos
          cuartos={partido.cuartos}
          equipos={[
            [partido.idClubLocal, local.nombre],
            [partido.idClubVisitante, visitante.nombre],
          ]}
          idPropio={club.idClub}
        />
      )}
    </section>
  );
}
