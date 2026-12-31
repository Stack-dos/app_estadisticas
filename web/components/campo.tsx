"use client";

import { Eye, EyeOff } from "lucide-react";
import { type ComponentProps, useId, useState } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface Props extends ComponentProps<typeof Input> {
  etiqueta: string;
  /** Con este nombre le llega el valor al formulario. */
  name: string;
}

/** Un campo de texto con su etiqueta. */
export function Campo({ etiqueta, ...input }: Props) {
  const id = useId();
  return (
    <div className="space-y-2">
      <label htmlFor={id} className="block font-semibold">
        {etiqueta}
      </label>
      <Input id={id} {...input} />
    </div>
  );
}

/** Una contraseña, con el ojo para verla mientras se escribe. */
export function CampoClave({ etiqueta, ...input }: Props) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const texto = visible ? "Ocultar contraseña" : "Mostrar contraseña";
  return (
    <div className="space-y-2">
      <label htmlFor={id} className="block font-semibold">
        {etiqueta}
      </label>
      <div className="relative">
        <Input id={id} {...input} type={visible ? "text" : "password"} className="pr-14" />
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label={texto}
          title={texto}
          onClick={() => setVisible(!visible)}
          className="absolute top-0.5 right-1 hover:translate-y-0"
        >
          {visible ? <EyeOff aria-hidden /> : <Eye aria-hidden />}
        </Button>
      </div>
    </div>
  );
}
