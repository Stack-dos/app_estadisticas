"use client";

import { ChevronDown, LogOut } from "lucide-react";
import { useState } from "react";
import useSWR from "swr";

import { AvisoError } from "@/components/aviso-error";
import { BotonTema } from "@/components/boton-tema";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { api, pedir } from "@/lib/api/cliente";
import { ErrorApi } from "@/lib/api/errores";
import { type Sesion, useAccionesSesion } from "@/lib/api/sesion";

/** El club activo, el modo y "Cerrar sesión". Es el unico lugar que dice cual es el club: las pantallas no lo repiten. */
export function BarraSuperior({ sesion }: { sesion: Sesion }) {
  const { elegirClub, cerrarSesion } = useAccionesSesion();
  const [fallo, setFallo] = useState<{ titulo: string; error: ErrorApi } | null>(null);

  async function intentar(titulo: string, accion: () => Promise<void>) {
    setFallo(null);
    try {
      await accion();
    } catch (error) {
      if (!(error instanceof ErrorApi)) throw error;
      setFallo({ titulo, error });
    }
  }

  return (
    <header className="sticky top-0 z-10 border-b bg-background px-6 py-2">
      <div className="flex min-h-10 items-center gap-2">
        <div className="min-w-0 flex-1">
          <ClubActivo
            club={sesion.club_activo}
            alElegir={(id) => intentar("No se pudo cambiar de club", () => elegirClub(id))}
          />
        </div>
        <BotonTema />
        <Button variant="ghost" onClick={() => intentar("No se pudo cerrar la sesión", cerrarSesion)}>
          <LogOut aria-hidden />
          Cerrar sesión
        </Button>
      </div>
      {fallo && <AvisoError {...fallo} />}
    </header>
  );
}

interface ClubActivoProps {
  club: Sesion["club_activo"];
  alElegir: (idClub: number) => void;
}

/** El nombre del club. Con mas de uno es un menu, para cambiarlo sin pasar por "Mis clubes". */
function ClubActivo({ club, alElegir }: ClubActivoProps) {
  // Si falla no se avisa: el club se ve igual y "Mis clubes" muestra el error
  const { data: clubes = [] } = useSWR("/api/clubes/propios", () => pedir(api.GET("/api/clubes/propios")));
  const nombre = club?.nombre ?? "Sin club elegido";
  if (clubes.length < 2) return <p className="truncate font-medium">{nombre}</p>;
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" className="-ml-4 max-w-full text-base" title="Cambiar de club">
          <span className="truncate">{nombre}</span>
          <ChevronDown aria-hidden />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="start" className="w-auto min-w-56">
        <DropdownMenuRadioGroup value={String(club?.idClub)} onValueChange={(id) => alElegir(Number(id))}>
          {clubes.map(({ idClub, nombre }) => (
            <DropdownMenuRadioItem key={idClub} value={String(idClub)}>
              {nombre}
            </DropdownMenuRadioItem>
          ))}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
