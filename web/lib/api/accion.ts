"use client";

import { useState } from "react";

import { ErrorApi } from "@/lib/api/errores";

export interface Fallo {
  /** Que no se pudo hacer, por ejemplo "No se pudo crear el club". */
  titulo: string;
  error: ErrorApi;
}

/**
 * Lo que pasa al apretar un boton que llama a la API: mientras espera, `enCurso`; si falla, `fallo`. Es el
 * equivalente de `ejecutar_mostrando_errores` en Flet.
 *
 *     const { fallo, enCurso, ejecutar } = useAccion();
 *     <Button disabled={enCurso} onClick={() => ejecutar("No se pudo borrar", () => borrar(id))} />
 */
export function useAccion() {
  const [fallo, setFallo] = useState<Fallo | null>(null);
  const [enCurso, setEnCurso] = useState(false);

  /** Devuelve si salio bien, para cerrar un dialogo o limpiar un campo solo en ese caso. */
  async function ejecutar(titulo: string, accion: () => Promise<unknown>): Promise<boolean> {
    setFallo(null);
    setEnCurso(true);
    try {
      await accion();
      return true;
    } catch (error) {
      if (!(error instanceof ErrorApi)) throw error; // un bug: que se vea, no que parezca un error de la API
      setFallo({ titulo, error });
      return false;
    } finally {
      setEnCurso(false);
    }
  }

  return { fallo, enCurso, ejecutar };
}
