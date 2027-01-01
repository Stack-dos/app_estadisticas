"use client";

import { type ReactNode, useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { useAccion } from "@/lib/api/accion";

interface DialogoProps {
  titulo: string;
  descripcion?: string;
  /** El boton que lo abre. Al cerrar, el foco vuelve a el. */
  disparador: ReactNode;
  /** Lo de adentro. Recibe como cerrarlo, para hacerlo cuando la accion salio bien. */
  children: (cerrar: () => void) => ReactNode;
}

/** Una ventana chica sobre la pantalla. Escape, la cruz y un clic afuera la cierran sin hacer nada. */
export function Dialogo({ titulo, descripcion, disparador, children }: DialogoProps) {
  const [abierto, setAbierto] = useState(false);
  return (
    <Dialog open={abierto} onOpenChange={setAbierto}>
      <DialogTrigger asChild>{disparador}</DialogTrigger>
      {/* Sin descripcion hay que decirlo: si no, Radix avisa que falta */}
      <DialogContent {...(descripcion ? {} : { "aria-describedby": undefined })}>
        <DialogHeader>
          <DialogTitle>{titulo}</DialogTitle>
          {descripcion && <DialogDescription>{descripcion}</DialogDescription>}
        </DialogHeader>
        {children(() => setAbierto(false))}
      </DialogContent>
    </Dialog>
  );
}

interface ConfirmacionProps extends Omit<DialogoProps, "children" | "descripcion"> {
  /** Que se pierde y que queda. */
  descripcion: string;
  /** El verbo, por ejemplo "Eliminar". Un "Sí" no dice que va a pasar. */
  boton: string;
  siFalla: string;
  /** Lo que no entra en la descripcion, por ejemplo una lista. */
  detalle?: ReactNode;
  alConfirmar: () => Promise<unknown>;
}

/** Pregunta antes de borrar algo. Si falla queda abierta, con el motivo. */
export function Confirmacion({ boton, siFalla, detalle, alConfirmar, ...dialogo }: ConfirmacionProps) {
  const { fallo, enCurso, ejecutar } = useAccion();
  return (
    <Dialogo {...dialogo}>
      {(cerrar) => (
        <>
          {detalle}
          {fallo && <AvisoError {...fallo} />}
          <DialogFooter>
            <Button
              variant="destructive"
              disabled={enCurso}
              onClick={async () => {
                if (await ejecutar(siFalla, alConfirmar)) cerrar();
              }}
            >
              {boton}
            </Button>
            <Button variant="ghost" onClick={cerrar}>
              Cancelar
            </Button>
          </DialogFooter>
        </>
      )}
    </Dialogo>
  );
}
