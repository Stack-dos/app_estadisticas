"use client";

import { ChevronDown, CircleQuestionMark, LogOut, Plus } from "lucide-react";
import Link from "next/link";
import { useSyncExternalStore } from "react";

import { AvisoError } from "@/components/aviso-error";
import { BotonTema } from "@/components/boton-tema";
import { EscudoClub } from "@/components/escudo-club";
import { Logo } from "@/components/logo";
import { Menu } from "@/components/menu";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useAccion } from "@/lib/api/accion";
import { useClubesPropios } from "@/lib/api/clubes";
import { type Sesion, useAccionesSesion } from "@/lib/api/sesion";

function alDesplazar(avisar: () => void) {
  window.addEventListener("scroll", avisar, { passive: true });
  return () => window.removeEventListener("scroll", avisar);
}
/** Si la pagina esta arriba de todo. */
const useArriba = () => useSyncExternalStore(alDesplazar, () => window.scrollY < 8, () => true);

/** El menu, el club activo, la guia, el modo y "Cerrar sesión". Es el unico lugar que dice cual es el club: las pantallas no lo repiten. Queda fija arriba. */
export function BarraSuperior({ sesion }: { sesion: Sesion }) {
  const { elegirClub, cerrarSesion } = useAccionesSesion();
  const { fallo, ejecutar } = useAccion();
  const arriba = useArriba();

  return (
    // El fondo va de lado a lado: lo que se desplaza pasa por detras. Por debajo de los dialogos, que son z-50
    // Arriba de todo y con un estadio detras, `globals.css` la deja transparente
    <header
      data-arriba={arriba || undefined}
      className="sticky top-0 z-40 bg-background text-foreground transition-[background-color]"
    >
      <div className="mx-auto max-w-[90rem] space-y-3 px-4 py-4 sm:px-8">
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
              alElegir={(id) => ejecutar("No se pudo cambiar de club", () => elegirClub(id))}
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
              onClick={() => ejecutar("No se pudo cerrar la sesión", cerrarSesion)}
            >
              <LogOut aria-hidden />
            </Button>
          </div>
        </div>
        {fallo && <AvisoError {...fallo} />}
      </div>
    </header>
  );
}

interface ClubActivoProps {
  club: Sesion["club_activo"];
  alElegir: (idClub: number) => void;
}

/** El club activo y el menu para cambiarlo. Esta tambien con un solo club: asi se ve que se puede sumar otro. */
function ClubActivo({ club, alElegir }: ClubActivoProps) {
  // Si falla no se avisa: el club se ve igual y "Mis clubes" muestra el error
  const { data: clubes = [] } = useClubesPropios();
  const nombre = club?.nombre ?? "Sin club elegido";
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="ghost" className="mr-1 max-w-64 min-w-0 shrink bg-card px-4 font-bold" title="Cambiar de club">
          {club && <EscudoClub nombre={club.nombre} className="h-7" />}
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
        {clubes.length > 0 && <DropdownMenuSeparator />}
        <DropdownMenuItem asChild>
          <Link href="/clubes">
            <Plus aria-hidden />
            Agregar club
          </Link>
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}
