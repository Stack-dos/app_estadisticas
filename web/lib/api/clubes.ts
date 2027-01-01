"use client";

import useSWR, { useSWRConfig } from "swr";

import { api, pedir } from "@/lib/api/cliente";
import type { ErrorApi } from "@/lib/api/errores";
import type { components } from "@/lib/api/esquema";
import type { Jugador } from "@/lib/api/jugadores";

export type Club = components["schemas"]["ClubDTO"];
type Inscripcion = components["schemas"]["InscripcionDTO"];

const CLAVE_PROPIOS = "/api/clubes/propios";
const CLAVE_RIVALES = "/api/clubes/rivales";
export const clavePlantel = (idClub: number) => `/api/clubes/${idClub}/jugadores`;
export const claveInscripciones = (idClub: number) => `/api/clubes/${idClub}/inscripciones`;

/** Los clubes del usuario: los que puede elegir como club activo. */
export function useClubesPropios() {
  return useSWR<Club[], ErrorApi>(CLAVE_PROPIOS, () => pedir(api.GET("/api/clubes/propios")));
}

/** Los clubes sin usuario: se crean solos al cargar o importar un partido. */
export function useClubesRivales() {
  return useSWR<Club[], ErrorApi>(CLAVE_RIVALES, () => pedir(api.GET("/api/clubes/rivales")));
}

/** Los jugadores que hoy estan en el club. */
export function usePlantel(idClub: number) {
  return useSWR<Jugador[], ErrorApi>(clavePlantel(idClub), () =>
    pedir(api.GET("/api/clubes/{id_club}/jugadores", { params: { path: { id_club: idClub } } })),
  );
}

/** Las inscripciones del club en los torneos. */
export function useInscripciones(idClub: number) {
  return useSWR<Inscripcion[], ErrorApi>(claveInscripciones(idClub), () =>
    pedir(api.GET("/api/clubes/{id_club}/inscripciones", { params: { path: { id_club: idClub } } })),
  );
}

/** Lo que cambia los clubes. Cada accion vuelve a pedir la lista que toco. */
export function useAccionesClubes() {
  const { mutate } = useSWRConfig();
  return {
    crear: async (nombre: string) => {
      await pedir(api.POST("/api/clubes", { body: { nombre } }));
      await mutate(CLAVE_PROPIOS);
    },
    renombrarRival: async (idClub: number, nombre: string) => {
      await pedir(api.PUT("/api/clubes/{id_club}", { params: { path: { id_club: idClub } }, body: { nombre } }));
      await mutate(CLAVE_RIVALES);
    },
    eliminarRival: async (idClub: number) => {
      await pedir(api.DELETE("/api/clubes/{id_club}", { params: { path: { id_club: idClub } } }));
      await mutate(CLAVE_RIVALES);
    },
  };
}
