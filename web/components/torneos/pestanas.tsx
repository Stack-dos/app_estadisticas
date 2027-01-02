"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const PESTANAS = [
  { ruta: "/competencias", texto: "Competencias" },
  { ruta: "/categorias", texto: "Categorías" },
  { ruta: "/inscripciones", texto: "Inscripciones" },
  { ruta: "/listas", texto: "Listas de buena fe" },
];

/** Las cuatro pantallas de Torneos. Son links y no pestañas de verdad: cada una tiene su direccion. */
export function PestanasTorneos() {
  const actual = usePathname().replace(/(.)\/$/, "$1"); // el build agrega la barra final y `next dev` no
  return (
    <nav aria-label="Torneos">
      <ul className="flex flex-wrap gap-x-6 border-b">
        {PESTANAS.map(({ ruta, texto }) => (
          <li key={ruta}>
            <Link
              href={ruta}
              aria-current={ruta === actual ? "page" : undefined}
              className="-mb-px flex h-11 items-center border-b-2 border-transparent font-medium text-muted-foreground transition-colors hover:text-foreground aria-[current=page]:border-foreground aria-[current=page]:font-bold aria-[current=page]:text-foreground"
            >
              {texto}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
