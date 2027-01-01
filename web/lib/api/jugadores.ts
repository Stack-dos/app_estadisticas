"use client";

import useSWR, { useSWRConfig } from "swr";

import { api, pedir } from "@/lib/api/cliente";
import { clavePlantel } from "@/lib/api/clubes";
import type { ErrorApi } from "@/lib/api/errores";
import type { components } from "@/lib/api/esquema";
import type { FilaBoxscore } from "@/lib/api/partidos";

export type Jugador = components["schemas"]["JugadorDTO"];
export type JugadorConClub = components["schemas"]["JugadorConClubDTO"];
export type DatosJugador = components["schemas"]["CrearJugadorDTO"];
export type JugadorNuevo = components["schemas"]["JugadorNuevoPedido"];

const CLAVE_TODOS = "/api/jugadores";
const pedirTodos = () => pedir(api.GET("/api/jugadores"));
const de = (idJugador: number) => ({ params: { path: { id_jugador: idJugador } } });

/** Los jugadores de todos los clubes, cada uno con el suyo. */
export function useTodosLosJugadores() {
  return useSWR<JugadorConClub[], ErrorApi>(CLAVE_TODOS, pedirTodos);
}

/** Lo que hizo un jugador en cada partido, del mas viejo al mas nuevo. Con `null` no pide nada. */
export function useBoxscoreJugador(id: number | null) {
  return useSWR<FilaBoxscore[], ErrorApi>(id === null ? null : `${CLAVE_TODOS}/${id}/boxscore`, () =>
    pedir(api.GET("/api/jugadores/{id_jugador}/boxscore", de(id!))),
  );
}

/** Los que ya estan cargados con ese nombre, en cualquier club. */
export async function buscarHomonimos({ nombre, apellido }: DatosJugador): Promise<JugadorConClub[]> {
  // Con uno de los dos vacio encontraria a todos los "Juan". Se deja pasar: el error lo da el alta
  if (!nombre.trim() || !apellido.trim()) return [];
  const query = { texto: `${nombre} ${apellido}` };
  const encontrados = await pedir(api.GET("/api/jugadores/busqueda", { params: { query } }));
  if (encontrados.length === 0) return [];
  const ids = new Set(encontrados.map(({ id }) => id));
  return (await pedirTodos()).filter(({ id }) => ids.has(id)); // la busqueda no dice el club
}

/** Lo que cambia los jugadores de un club. Cada accion vuelve a pedir las dos listas donde se ven. */
export function useAccionesJugadores(idClub: number) {
  const { mutate } = useSWRConfig();

  async function guardar(respuesta: Promise<{ data?: unknown }>): Promise<void> {
    await pedir(respuesta);
    await Promise.all([mutate(clavePlantel(idClub)), mutate(CLAVE_TODOS)]);
  }

  return {
    crear: (jugador: JugadorNuevo) =>
      guardar(api.POST("/api/clubes/{id_club}/jugadores", { params: { path: { id_club: idClub } }, body: jugador })),
    /** Suma al club un jugador que ya existe y hoy no tiene ninguno. */
    sumar: (idJugador: number, fechaDesde: string) =>
      guardar(api.POST("/api/jugadores/{id_jugador}/vinculo", { ...de(idJugador), body: { idClub, fechaDesde } })),
    editar: (idJugador: number, datos: DatosJugador) =>
      guardar(api.PUT("/api/jugadores/{id_jugador}", { ...de(idJugador), body: datos })),
    darDeBaja: (idJugador: number, fechaHasta: string) =>
      guardar(api.POST("/api/jugadores/{id_jugador}/vinculo/cierre", { ...de(idJugador), body: { fechaHasta } })),
    eliminar: (idJugador: number) => guardar(api.DELETE("/api/jugadores/{id_jugador}", de(idJugador))),
  };
}
