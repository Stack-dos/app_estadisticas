import { Celda, idCelda, moverConTeclado } from "@/components/planilla-boxscore/celda";
import {
  CLAVE_TOTALES,
  COLUMNAS_TOTALES,
  type EdicionTotales,
  type ErrorCelda,
  hayTiros,
  puntosDeTotales,
  separador,
} from "@/components/planilla-boxscore/modelo";
import { ListaErrores } from "@/components/planilla-boxscore/planilla";
import { cn } from "@/lib/utils";

interface Props {
  id: string;
  equipo: string;
  edicion: EdicionTotales;
  errores: readonly ErrorCelda[];
  alCambiar: (edicion: EdicionTotales) => void;
}

/** Los totales de un equipo en una fila, para cuando no se tiene su planilla. Alcanza con los puntos. */
export function TotalesEquipo({ id, equipo, edicion, errores, alCambiar }: Props) {
  const calculados = hayTiros(edicion.celdas);
  const errorDe = (campo: ErrorCelda["campo"]) => errores.find((error) => error.campo === campo)?.mensaje;
  const titulo = "h-10 px-1 text-center text-sm font-semibold text-muted-foreground";
  return (
    <div className="space-y-3 rounded-xl bg-card p-3">
      <div className="overflow-x-auto">
        <table aria-label={`Totales de ${equipo}`} onKeyDown={moverConTeclado} className="mx-auto">
          <thead>
            <tr>
              <th scope="col" className="pr-3 text-left text-sm font-semibold text-muted-foreground">
                Equipo
              </th>
              <th scope="col" className={titulo}>
                PTS
              </th>
              {COLUMNAS_TOTALES.map(({ campo, sigla, nombre }) => (
                <th key={campo} scope="col" title={nombre} className={cn(titulo, separador(campo))}>
                  {sigla}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            <tr className="border-t">
              <th scope="row" className="pr-3 text-left font-semibold whitespace-nowrap">
                {equipo}
              </th>
              <td className="px-0.5 py-1">
                <Celda
                  id={idCelda(id, CLAVE_TOTALES, "puntos")}
                  aria-label={`${equipo}, PTS`}
                  error={errorDe("puntos")}
                  readOnly={calculados}
                  value={calculados ? String(puntosDeTotales(edicion)) : edicion.puntos}
                  alCambiar={(puntos) => alCambiar({ ...edicion, puntos })}
                  className="font-extrabold"
                />
              </td>
              {COLUMNAS_TOTALES.map(({ campo, sigla }) => (
                <td key={campo} className={cn("px-0.5 py-1", separador(campo))}>
                  <Celda
                    id={idCelda(id, CLAVE_TOTALES, campo)}
                    aria-label={`${equipo}, ${sigla}`}
                    error={errorDe(campo)}
                    value={edicion.celdas[campo] ?? ""}
                    alCambiar={(texto) => alCambiar({ ...edicion, celdas: { ...edicion.celdas, [campo]: texto } })}
                  />
                </td>
              ))}
            </tr>
          </tbody>
        </table>
      </div>
      <p className="px-1 text-muted-foreground">
        Si cargás los tiros, los puntos se calculan solos. Si solo sabés el resultado, dejá los tiros vacíos y escribí
        los puntos.
      </p>
      <ListaErrores errores={errores} nombre={() => equipo} />
    </div>
  );
}
