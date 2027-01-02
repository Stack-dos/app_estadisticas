import { Confirmacion } from "@/components/dialogo";
import { type Archivo, cambioDeResultado, ESTADOS, sePuedeRevisar } from "@/components/importacion/tanda";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const TONOS: Partial<Record<Archivo["estado"], string>> = {
  importado: "bg-exito text-exito-foreground",
  ambiguos: "bg-aviso text-aviso-foreground",
  totales: "bg-destructive/20 text-destructive",
  rechazado: "bg-destructive/20 text-destructive",
  fallo: "bg-destructive/20 text-destructive",
};

interface Props {
  tanda: readonly Archivo[];
  tildados: readonly number[];
  deshabilitado: boolean;
  alTildar: (id: number) => void;
  alRevisar: (id: number) => void;
  alRecalcular: (archivo: Archivo) => Promise<void>;
}

/** Los archivos elegidos, cada uno con su estado y lo que se puede hacer con el. */
export function TablaTanda({ tanda, tildados, deshabilitado, alTildar, alRevisar, alRecalcular }: Props) {
  const columnas: Columna<Archivo>[] = [
    {
      titulo: "Importar",
      celda: (archivo) =>
        archivo.estado === "listo" && (
          <input
            type="checkbox"
            aria-label={`Importar ${archivo.nombre} sin revisar`}
            disabled={deshabilitado}
            checked={tildados.includes(archivo.id)}
            onChange={() => alTildar(archivo.id)}
            className="size-5 cursor-pointer align-middle accent-primary"
          />
        ),
    },
    { titulo: "Archivo", celda: (archivo) => <p className="min-w-64 font-bold wrap-anywhere whitespace-normal">{archivo.nombre}</p> },
    {
      titulo: "Partido",
      celda: ({ planilla }) => (
        <p className="min-w-40 whitespace-normal">
          {planilla ? `${planilla.local.club} vs ${planilla.visitante.club}` : "—"}
        </p>
      ),
    },
    {
      titulo: "Estado",
      celda: ({ estado, causa }) => (
        <>
          <span className={cn("rounded-full px-3 py-1 text-sm font-bold", TONOS[estado] ?? "bg-secondary")}>
            {ESTADOS[estado]}
          </span>
          {causa && <p className="mt-2 min-w-56 wrap-anywhere whitespace-normal">{causa}</p>}
        </>
      ),
    },
    {
      titulo: "Acciones",
      celda: (archivo) => {
        if (sePuedeRevisar(archivo)) {
          return (
            <Button
              variant="ghost"
              disabled={deshabilitado}
              aria-label={`Revisar ${archivo.nombre}`}
              onClick={() => alRevisar(archivo.id)}
            >
              Revisar
            </Button>
          );
        }
        return archivo.estado === "totales" && <Recalcular archivo={archivo} alRecalcular={alRecalcular} />;
      },
      numerica: true,
    },
  ];
  return (
    <TablaDatos
      nombre="Archivos elegidos"
      columnas={columnas}
      filas={tanda}
      clave={(archivo) => archivo.id}
      vacio={{ mensaje: "" }}
    />
  );
}

/** Cambia lo que dice el archivo, y a veces el resultado: por eso muestra que cambia antes de aceptar. */
function Recalcular({ archivo, alRecalcular }: { archivo: Archivo; alRecalcular: Props["alRecalcular"] }) {
  const cambio = archivo.planilla && cambioDeResultado(archivo.planilla, archivo.diferencias);
  return (
    <Confirmacion
      titulo="Recalcular totales"
      descripcion="La fila TOTALES no coincide con la suma de los jugadores. Se va a importar con la suma en lugar de estos valores."
      detalle={
        <>
          <ul className="max-h-60 list-inside list-disc overflow-y-auto">
            {archivo.diferencias.map(({ equipo, columna, suma, total }) => (
              <li key={`${equipo}-${columna}`}>
                {equipo}, {columna}: jugadores {suma}, TOTALES {total}
              </li>
            ))}
          </ul>
          {cambio && <p className="rounded-xl bg-aviso px-4 py-3 font-semibold text-aviso-foreground">{cambio}</p>}
        </>
      }
      boton="Recalcular"
      siFalla="No se pudieron recalcular los totales"
      alConfirmar={() => alRecalcular(archivo)}
      disparador={
        <Button variant="ghost" aria-label={`Recalcular totales de ${archivo.nombre}`}>
          Recalcular totales
        </Button>
      }
    />
  );
}
