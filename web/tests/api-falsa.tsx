import type { ReactNode } from "react";
import { SWRConfig } from "swr";
import { vi } from "vitest";

import type { Sesion } from "@/lib/api/sesion";

type Respuesta = { estado?: number; cuerpo?: unknown };

/** Reemplaza `fetch`: contesta segun "METODO /ruta" y guarda los pedidos que recibio. */
export function simularApi(respuestas: Record<string, Respuesta>) {
  const pedidos: Request[] = [];
  vi.spyOn(globalThis, "fetch").mockImplementation(async (entrada) => {
    const pedido = entrada as Request;
    pedidos.push(pedido.clone());
    const clave = `${pedido.method} ${new URL(pedido.url).pathname}`;
    const respuesta = respuestas[clave];
    if (!respuesta) throw new Error(`El test no preparo una respuesta para ${clave}`);
    const { estado = 200, cuerpo } = respuesta;
    return new Response(cuerpo === undefined ? null : JSON.stringify(cuerpo), { status: estado });
  });
  return pedidos;
}

/** Cada test con su propia memoria de datos, para que no vea lo que pidio el anterior. */
export function DatosNuevos({ children }: { children: ReactNode }) {
  return <SWRConfig value={{ provider: () => new Map(), shouldRetryOnError: false }}>{children}</SWRConfig>;
}

export const SESION: Sesion = {
  usuario: { idUsuario: 1, nombre: "Ana", email: "ana@club.com" },
  club_activo: { idClub: 7, nombre: "Atenas" },
};
