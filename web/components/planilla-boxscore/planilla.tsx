import { Celda, idCelda, moverConTeclado } from "@/components/planilla-boxscore/celda";
import {
  type Campo,
  COLUMNAS,
  type Edicion,
  type ErrorCelda,
  type Fila,
  hayTiros,
  jugo,
  numeros,
  puntosDe,
  separador,
  sumar,
} from "@/components/planilla-boxscore/modelo";
import { textoMinutos } from "@/lib/minutos";
import { cn } from "@/lib/utils";

interface Props {
  /** Distingue los `id` de las celdas cuando hay dos planillas en la pantalla. */
  id: string;
  equipo: string;
  rival?: boolean;
  filas: readonly Fila[];
  /** Los que hay que marcar. Vacio hasta que se intenta avanzar: no se corrige a quien todavia esta escribiendo. */
  errores: readonly ErrorCelda[];
  alCambiar: (clave: string, cambio: Partial<Edicion>) => void;
}

const TITULO = "h-10 px-1 text-center text-sm font-semibold text-muted-foreground";
// El nombre queda a la vista al correr la tabla al costado. Lleva fondo propio, asi que tambien lo cambia con su fila
const FIJA = "sticky left-0 z-10 bg-card pr-3 pl-2 text-left group-focus-within/fila:bg-muted";

/** La planilla de un equipo: una fila por jugador y abajo la suma. No guarda nada: avisa cada cambio a la pantalla. */
export function PlanillaBoxscore({ id, equipo, rival = false, filas, errores, alCambiar }: Props) {
  const total = sumar(filas);
  const errorDe = (clave: string, campo: ErrorCelda["campo"]) =>
    errores.find((error) => error.clave === clave && error.campo === campo)?.mensaje;

  return (
    <div className="space-y-3 rounded-xl bg-card p-3">
      <div className="overflow-x-auto">
        <table aria-label={`Planilla de ${equipo}`} onKeyDown={moverConTeclado} className="mx-auto">
          <thead>
            <tr>
              <th scope="col" className={cn(TITULO, FIJA)}>
                {equipo}
              </th>
              <th scope="col" title="Dorsal (opcional)" className={TITULO}>
                N.º
              </th>
              <th scope="col" title="Titular (opcional)" className={TITULO}>
                Tit
              </th>
              <th scope="col" title="Puntos: se calculan solos con los tiros" className={TITULO}>
                PTS
              </th>
              {COLUMNAS.map(({ campo, sigla, nombre }) => (
                <th key={campo} scope="col" title={nombre} className={cn(TITULO, separador(campo))}>
                  {sigla}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {filas.map((fila) => {
              const { clave, titulo } = fila;
              const celda = (campo: ErrorCelda["campo"]) => ({
                id: idCelda(id, clave, campo),
                error: errorDe(clave, campo),
              });
              const cambiarCelda = (campo: Campo, texto: string) =>
                alCambiar(clave, { celdas: { ...fila.celdas, [campo]: texto } });
              return (
                <tr key={clave} className="group/fila border-t focus-within:bg-muted">
                  <th scope="row" className={cn(FIJA, "max-w-56 min-w-36 leading-tight font-semibold")}>
                    {fila.idJugador !== null ? (
                      titulo
                    ) : (
                      <div className="flex gap-1">
                        {(["nombre", "apellido"] as const).map((campo) => (
                          <Celda
                            key={campo}
                            {...celda(campo)}
                            data-texto
                            inputMode="text"
                            aria-label={`${titulo}, ${campo}`}
                            placeholder={campo === "nombre" ? "Nombre" : "Apellido"}
                            value={fila[campo]}
                            alCambiar={(texto) => alCambiar(clave, { [campo]: texto })}
                            className="w-24 px-2 text-left font-normal"
                          />
                        ))}
                      </div>
                    )}
                  </th>
                  <td className="px-0.5">
                    <Celda
                      {...celda("dorsal")}
                      aria-label={`${titulo}, dorsal`}
                      value={fila.dorsal}
                      alCambiar={(dorsal) => alCambiar(clave, { dorsal })}
                    />
                  </td>
                  <td className="px-0.5 text-center">
                    <input
                      type="checkbox"
                      aria-label={`${titulo}, titular`}
                      checked={fila.titular}
                      onChange={(evento) => alCambiar(clave, { titular: evento.target.checked })}
                      className="size-5 cursor-pointer align-middle accent-primary outline-none focus-visible:ring-3 focus-visible:ring-ring"
                    />
                  </td>
                  <td className="min-w-12 text-center font-extrabold tabular-nums">
                    {jugo(fila) || hayTiros(fila.celdas) ? puntosDe(numeros(fila.celdas)) : ""}
                  </td>
                  {COLUMNAS.map(({ campo, sigla }) => (
                    <td key={campo} className={cn("px-0.5 py-1", separador(campo))}>
                      <Celda
                        {...celda(campo)}
                        aria-label={`${titulo}, ${sigla}`}
                        value={fila.celdas[campo] ?? ""}
                        alCambiar={(texto) => cambiarCelda(campo, texto)}
                        className={campo === "minutosJugados" ? "w-14" : undefined} // entra "32:15"
                      />
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
          <tfoot>
            <tr className="border-t-2 font-bold tabular-nums">
              <th scope="row" className={cn(FIJA, "h-11")}>
                Equipo
              </th>
              <td />
              <td />
              <td className={cn("cifra text-center text-2xl", rival ? "text-foreground" : "text-marca-texto")}>
                {puntosDe(total)}
              </td>
              {COLUMNAS.map(({ campo }) => (
                <td key={campo} className={cn("text-center", separador(campo))}>
                  {campo === "minutosJugados" ? textoMinutos(total[campo]) : total[campo]}
                </td>
              ))}
            </tr>
          </tfoot>
        </table>
      </div>
      <ListaErrores errores={errores} nombre={(clave) => filas.find((fila) => fila.clave === clave)?.titulo ?? equipo} />
    </div>
  );
}

/** Los errores escritos, con el jugador: el rojo de la celda solo dice donde. */
export function ListaErrores({
  errores,
  nombre,
}: {
  errores: readonly ErrorCelda[];
  nombre: (clave: string) => string;
}) {
  if (errores.length === 0) return null;
  return (
    <ul role="alert" className="px-1 font-medium text-destructive">
      {errores.map(({ clave, campo, mensaje }) => (
        <li key={`${clave}-${campo}-${mensaje}`}>
          {nombre(clave)}: {mensaje}
        </li>
      ))}
    </ul>
  );
}
