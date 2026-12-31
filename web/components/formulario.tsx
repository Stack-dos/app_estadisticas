"use client";

import type { ReactNode, SubmitEvent } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Button } from "@/components/ui/button";
import { useAccion } from "@/lib/api/accion";
import { cn } from "@/lib/utils";

/** Lo que se escribio en cada campo, por su `name`. Una casilla sin tildar no esta. */
export type Valores = Partial<Record<string, string>>;

interface Props {
  /** Texto del boton que envia. Enter en un campo hace lo mismo. */
  boton: string;
  /** Titulo del aviso si falla, por ejemplo "No se pudo crear el club". */
  siFalla: string;
  alEnviar: (valores: Valores) => Promise<unknown>;
  /** Otros botones, al lado del principal. */
  secundarios?: ReactNode;
  className?: string;
  children: ReactNode;
}

/**
 * Un formulario: junta los campos, evita mandarlo dos veces y muestra el error.
 *
 * No valida nada: las reglas estan en el dominio, en Python, y sus mensajes llegan con el error. Por eso `noValidate`
 * apaga los avisos propios del navegador. Si falla, lo escrito queda para corregirlo; si
 * sale bien, los campos se vacian.
 */
export function Formulario({ boton, siFalla, alEnviar, secundarios, className, children }: Props) {
  const { fallo, enCurso, ejecutar } = useAccion();

  function enviar(evento: SubmitEvent<HTMLFormElement>) {
    evento.preventDefault(); // si no, el navegador recarga la pagina
    if (enCurso) return;
    const formulario = evento.currentTarget;
    const valores = Object.fromEntries(new FormData(formulario)) as Valores;
    void ejecutar(siFalla, () => alEnviar(valores)).then((salioBien) => {
      if (salioBien) formulario.reset();
    });
  }

  return (
    <form noValidate onSubmit={enviar} className={cn("space-y-5", className)}>
      {children}
      {fallo && <AvisoError {...fallo} />}
      <div className="flex flex-wrap items-center gap-2.5">
        <Button type="submit" size="lg" disabled={enCurso}>
          {boton}
        </Button>
        {secundarios}
      </div>
    </form>
  );
}
