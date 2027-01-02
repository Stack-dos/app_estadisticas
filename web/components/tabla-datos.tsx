import type { ReactNode } from "react";

import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

export interface Columna<Fila> {
  titulo: string;
  celda: (fila: Fila) => ReactNode;
  /** A la derecha y con cifras del mismo ancho: las unidades quedan una debajo de la otra. */
  numerica?: boolean;
}

interface Props<Fila> {
  /** Que lista la tabla, por ejemplo "Jugadores". Lo leen los lectores de pantalla. */
  nombre: string;
  columnas: readonly Columna<Fila>[];
  filas: readonly Fila[];
  /** Lo que identifica a cada fila: su id, no su posicion. */
  clave: (fila: Fila) => string | number;
  /** Que se muestra sin filas. Es obligatorio: una tabla vacia tiene que decir que hacer. */
  vacio: { mensaje: string; accion?: ReactNode };
}

/**
 * La tabla de todas las pantallas: numeros a la derecha y la fila que responde al mouse. Una celda puede acompañarla
 * con `group-hover/fila:`.
 */
export function TablaDatos<Fila>({ nombre, columnas, filas, clave, vacio }: Props<Fila>) {
  if (filas.length === 0) {
    return (
      <div className="flex flex-col items-start gap-4 rounded-xl bg-card p-6">
        <p className="text-muted-foreground">{vacio.mensaje}</p>
        {vacio.accion}
      </div>
    );
  }
  const alineacion = (columna: Columna<Fila>) => (columna.numerica ? "text-right tabular-nums" : undefined);
  return (
    <div className="rounded-xl bg-card px-3 pt-3 pb-1.5">
      <Table aria-label={nombre}>
        <TableHeader>
          <TableRow className="hover:bg-transparent">
            {columnas.map((columna) => (
              <TableHead key={columna.titulo} scope="col" className={alineacion(columna)}>
                {columna.titulo}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {filas.map((fila) => (
            <TableRow key={clave(fila)} className="group/fila">
              {columnas.map((columna) => (
                <TableCell key={columna.titulo} className={alineacion(columna)}>
                  {columna.celda(fila)}
                </TableCell>
              ))}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
