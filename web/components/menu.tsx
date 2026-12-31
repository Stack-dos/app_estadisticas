"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

import { DESTINOS, destinoDe } from "@/lib/destinos";

/** Las secciones de la app, en una fila de pastillas. La actual queda llena. */
export function Menu() {
  const actual = destinoDe(usePathname());
  return (
    <nav aria-label="Secciones" className="rounded-full bg-card p-1 max-lg:rounded-3xl">
      <ul className="flex flex-wrap gap-0.5">
        {DESTINOS.map((destino) => (
          <li key={destino.ruta}>
            <Link
              href={destino.ruta}
              aria-current={destino === actual ? "page" : undefined}
              className="flex h-11 items-center rounded-full px-4 font-medium whitespace-nowrap transition-colors hover:bg-muted aria-[current=page]:bg-primary aria-[current=page]:font-bold aria-[current=page]:text-primary-foreground"
            >
              {destino.texto}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
