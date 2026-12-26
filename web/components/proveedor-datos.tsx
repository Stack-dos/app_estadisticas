"use client";

import type { ReactNode } from "react";
import { SWRConfig } from "swr";

/**
 * Como se piden y se guardan en memoria los datos de la API (SWR).
 *
 * Los reintentos y las recargas automaticas estan pensados para una red que se corta y datos que cambia otra persona.
 * Aca la API esta en la misma PC y la usa uno solo: si falla, se avisa enseguida.
 */
export function ProveedorDatos({ children }: { children: ReactNode }) {
  return (
    <SWRConfig value={{ shouldRetryOnError: false, revalidateOnFocus: false, revalidateOnReconnect: false }}>
      {children}
    </SWRConfig>
  );
}
