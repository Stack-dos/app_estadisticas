"use client";

import { Moon, Sun } from "lucide-react";

import { Button } from "@/components/ui/button";
import { cambiarTema, useTema } from "@/lib/tema";

/** Pasa de modo oscuro a claro y al reves. El texto dice a que modo va, no en cual esta. */
export function BotonTema() {
  const oscuro = useTema() === "oscuro";
  const texto = oscuro ? "Usar modo claro" : "Usar modo oscuro";
  return (
    <Button
      variant="ghost"
      size="icon"
      aria-label={texto}
      title={texto}
      onClick={() => cambiarTema(oscuro ? "claro" : "oscuro")}
    >
      {oscuro ? <Sun aria-hidden /> : <Moon aria-hidden />}
    </Button>
  );
}
