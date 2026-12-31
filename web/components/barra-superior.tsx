"use client";

import { ChevronDown, CircleQuestionMark, LogOut } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import useSWR from "swr";

import { AvisoError } from "@/components/aviso-error";
import { BotonTema } from "@/components/boton-tema";
import { EscudoClub } from "@/components/escudo-club";
import { Logo } from "@/components/logo";
import { Menu } from "@/components/menu";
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

/** El menu, el club activo, la guia, el modo y "Cerrar sesión". Es el unico lugar que dice cual es el club: las pantallas no lo repiten. */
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
    <header className="mx-auto max-w-[90rem] space-y-3 px-4 py-4 sm:px-8">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-3">
        <Link href="/inicio" className="rounded-full">
          <Logo />
        </Link>
        {/* En una ventana angosta baja a su propio renglon */}
        <div className="max-lg:order-last max-lg:w-full">
          <Menu />
        </div>
        <div className="ml-auto flex min-w-0 items-center">
          <ClubActivo
            club={sesion.club_activo}
            alElegir={(id) => intentar("No se pudo cambiar de club", () => elegirClub(id))}
          />
          <Button asChild variant="ghost" size="icon">
            <Link href="/guia" aria-label="Guía" title="Guía">
              <CircleQuestionMark aria-hidden />
            </Link>
          </Button>
          <BotonTema />
          <Button
            variant="ghost"
            size="icon"
            aria-label="Cerrar sesión"
            title="Cerrar sesión"
            onClick={() => intentar("No se pudo cerrar la sesión", cerrarSesion)}
          >
            <LogOut aria-hidden />
          </Button>
        </div>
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
  const escudo = club && <EscudoClub nombre={club.nombre} className="h-7" />;
  if (clubes.length < 2) {
    return (
      <p className="flex min-w-0 items-center gap-2.5 px-2 font-bold">
        {escudo}
        <span className="truncate">{nombre}</span>
      </p>
    );
  }
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" className="max-w-64 min-w-0 shrink px-3 font-bold" title="Cambiar de club">
          {escudo}
          <span className="truncate">{nombre}</span>
          <ChevronDown aria-hidden />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-auto min-w-56">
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
