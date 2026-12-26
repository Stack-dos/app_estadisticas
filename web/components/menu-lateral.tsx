"use client";

import { CircleHelp, type LucideIcon } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { DESTINOS, destinoDe } from "@/lib/destinos";
import { NOMBRE_APP } from "@/lib/marca";

/** El menu de las pantallas internas. En una ventana angosta quedan solo los iconos. */
export function MenuLateral() {
  const actual = destinoDe(usePathname());
  return (
    <aside className="sticky top-0 flex h-dvh w-16 shrink-0 flex-col gap-4 overflow-y-auto border-r border-sidebar-border bg-sidebar p-2 text-sidebar-foreground lg:w-56 lg:p-3">
      <Link href="/inicio" className="flex items-center justify-center gap-3 rounded-lg py-2 lg:justify-start lg:px-2">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/logo/statspro-isotipo.svg" alt="" width={40} height={40} />
        <span className="text-xl font-semibold text-foreground max-lg:sr-only">{NOMBRE_APP}</span>
      </Link>
      <nav aria-label="Secciones" className="flex-1">
        <ul className="space-y-1">
          {DESTINOS.map((destino) => (
            <li key={destino.ruta}>
              <EnlaceMenu {...destino} elegido={destino === actual} />
            </li>
          ))}
        </ul>
      </nav>
      <EnlaceMenu ruta="/guia" texto="Guía" icono={CircleHelp} elegido={false} />
    </aside>
  );
}

interface EnlaceProps {
  ruta: string;
  texto: string;
  icono: LucideIcon;
  elegido: boolean;
}

function EnlaceMenu({ ruta, texto, icono: Icono, elegido }: EnlaceProps) {
  return (
    <Link
      href={ruta}
      title={texto}
      aria-current={elegido ? "page" : undefined}
      className="flex h-11 items-center justify-center gap-3 rounded-lg px-3 hover:bg-accent hover:text-accent-foreground aria-[current=page]:bg-sidebar-accent aria-[current=page]:font-semibold aria-[current=page]:text-sidebar-accent-foreground lg:justify-start"
    >
      <Icono className="size-5 shrink-0" aria-hidden />
      <span className="max-lg:sr-only">{texto}</span>
    </Link>
  );
}
