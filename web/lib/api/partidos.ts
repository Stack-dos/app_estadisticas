"use client";

import useSWR, { useSWRConfig } from "swr";

import { api, pedir } from "@/lib/api/cliente";
import type { ErrorApi } from "@/lib/api/errores";
import type { components } from "@/lib/api/esquema";

export type PartidoResumen = components["schemas"]["PartidoResumenDTO"];
export type Partido = components["schemas"]["PartidoDTO"];
export type Cuarto = components["schemas"]["CuartoDTO"];
export type FilaBoxscore = components["schemas"]["BoxscoreFilaDTO"];
export type FilaTotales = components["schemas"]["TotalesEquipoFilaDTO"];
export type Lider = components["schemas"]["LiderClubDTO"];
export type Estadistica = components["schemas"]["EstadisticaInputDTO"];
export type Totales = components["schemas"]["TotalesEquipoDTO"];
export type CargaPartido = components["schemas"]["CargarPartidoPedido"];

const CLAVE_PARTIDOS = "/api/partidos";
const dePartido = (id: number) => ({ params: { path: { id_partido: id } } });

/** Los partidos de un club, del mas viejo al mas nuevo. Con `null`, los de todos los clubes. */
export function usePartidos(idClub: number | null) {
  return useSWR<PartidoResumen[], ErrorApi>([CLAVE_PARTIDOS, idClub], () =>
    pedir(api.GET("/api/partidos", { params: { query: idClub === null ? {} : { idClub } } })),
  );
}

export const claveLideres = (idClub: number) => `/api/clubes/${idClub}/lideres`;

/** Los totales de cada jugador del club, del que mas puntos promedia al que menos. Con `null` no pide nada. */
export function useLideres(idClub: number | null) {
  return useSWR<Lider[], ErrorApi>(idClub === null ? null : claveLideres(idClub), () =>
    pedir(api.GET("/api/clubes/{id_club}/lideres", { params: { path: { id_club: idClub! } } })),
  );
}

export interface PartidoCompleto {
  partido: Partido;
  boxscore: FilaBoxscore[];
  totales: FilaTotales[];
}

/** Un partido con sus estadisticas. Son tres pedidos a la vez, y se espera a los tres. Con `null` no pide nada. */
export function usePartido(id: number | null) {
  return useSWR<PartidoCompleto, ErrorApi>(id === null ? null : `${CLAVE_PARTIDOS}/${id}`, async () => {
    const [partido, boxscore, totales] = await Promise.all([
      pedir(api.GET("/api/partidos/{id_partido}", dePartido(id!))),
      pedir(api.GET("/api/partidos/{id_partido}/boxscore", dePartido(id!))),
      pedir(api.GET("/api/partidos/{id_partido}/totales", dePartido(id!))),
    ]);
    return { partido, boxscore, totales };
  });
}

/** Lo que cambia los partidos. */
export function useAccionesPartidos() {
  const { mutate } = useSWRConfig();
  return {
    /** Guarda el partido entero en un solo pedido. Con `id` reemplaza ese partido; sin `id` crea uno. */
    guardar: async (carga: CargaPartido, id: number | null) => {
      if (id === null) await pedir(api.POST("/api/partidos", { body: carga }));
      else await pedir(api.PUT("/api/partidos/{id_partido}", { ...dePartido(id), body: carga }));
      await mutate(() => true); // puede crear al rival, sus jugadores y su lista: se vuelve a pedir todo
    },
    /** `alBorrar` corre antes de refrescar: la pantalla del partido borrado tiene que irse primero. */
    eliminar: async (id: number, alBorrar: () => void) => {
      await pedir(api.DELETE("/api/partidos/{id_partido}", dePartido(id)));
      alBorrar();
      await mutate((clave) => clave !== `${CLAVE_PARTIDOS}/${id}`);
    },
  };
}
