"use client";

import useSWR, { useSWRConfig } from "swr";

import { api, pedir } from "@/lib/api/cliente";
import type { ErrorApi } from "@/lib/api/errores";
import type { components } from "@/lib/api/esquema";

export type Sesion = components["schemas"]["SesionRespuesta"];
type Credenciales = components["schemas"]["IniciarSesionPedido"];
type CuentaNueva = components["schemas"]["RegistrarDTO"];

const CLAVE_SESION = "/api/sesion";

/** Quien esta logueado y su club activo. Se pide una sola vez, aunque la usen varios componentes. */
export function useSesion() {
  return useSWR<Sesion, ErrorApi>(CLAVE_SESION, () => pedir(api.GET("/api/sesion")));
}

/** Las acciones que cambian la sesion. */
export function useAccionesSesion() {
  const { mutate } = useSWRConfig();

  /** Todo lo que se ve depende del usuario y su club: se guarda la sesion nueva y se vuelve a pedir el resto. */
  async function reemplazar(sesion: Sesion): Promise<void> {
    await mutate(CLAVE_SESION, sesion, { revalidate: false });
    await mutate((clave) => clave !== CLAVE_SESION, undefined, { revalidate: true });
  }

  return {
    iniciarSesion: async (credenciales: Credenciales) =>
      reemplazar(await pedir(api.POST("/api/sesion", { body: credenciales }))),
    /** Crea la cuenta y queda logueado, sin recordar la sesion. */
    registrar: async (cuenta: CuentaNueva) => reemplazar(await pedir(api.POST("/api/usuarios", { body: cuenta }))),
    elegirClub: async (idClub: number) =>
      reemplazar(await pedir(api.PUT("/api/sesion/club", { body: { idClub } }))),
    cerrarSesion: async () => {
      await pedir(api.DELETE("/api/sesion"));
      await reemplazar({ usuario: null, club_activo: null });
    },
  };
}
