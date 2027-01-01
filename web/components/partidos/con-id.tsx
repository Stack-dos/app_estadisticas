"use client";

import { useSearchParams } from "next/navigation";
import { type ReactNode, Suspense } from "react";

import { Skeleton } from "@/components/ui/skeleton";

/**
 * Le pasa a la pantalla el partido de la direccion: 5 en `/partidos/ver?id=5`, o `null` si no hay uno valido.
 *
 * Va como parametro y no como `/partidos/ver/5` porque el front se compila a archivos: haria falta uno por partido. Y
 * va dentro de `Suspense` porque al compilar todavia no se sabe el id: el archivo se arma con el esqueleto.
 */
export function ConIdDePartido({ children }: { children: (id: number | null) => ReactNode }) {
  return (
    <Suspense fallback={<Skeleton className="m-8 h-64" />}>
      <Leer>{children}</Leer>
    </Suspense>
  );
}

function Leer({ children }: { children: (id: number | null) => ReactNode }) {
  const id = Number(useSearchParams().get("id"));
  return children(Number.isInteger(id) && id > 0 ? id : null);
}
