"use client";

import useSWR, { useSWRConfig } from "swr";

import { api, pedir } from "@/lib/api/cliente";
import { claveInscripciones } from "@/lib/api/clubes";
import type { ErrorApi } from "@/lib/api/errores";
import type { components } from "@/lib/api/esquema";
import type { Jugador } from "@/lib/api/jugadores";

export type Categoria = components["schemas"]["CategoriaDTO"];
export type Competencia = components["schemas"]["CompetenciaDTO"] & { categorias: Categoria[] };
export type CompetenciaNueva = components["schemas"]["CrearCompetenciaDTO"];
export type Inscripcion = components["schemas"]["InscripcionDTO"];
export type InscripcionNueva = components["schemas"]["InscribirClubDTO"];
export type Listado = components["schemas"]["ListadoJugadoresDTO"];
export type VistaPrevia = components["schemas"]["PreviewImportacionListaDTO"];
export type Destino = Omit<components["schemas"]["VistaPreviaListaPedido"], "listado">;
export type ImportacionLista = components["schemas"]["ImportarListaPedido"];
export type ResultadoImportacion = components["schemas"]["ResultadoImportacionListaDTO"];

const CLAVE_CATEGORIAS = "/api/categorias";
const CLAVE_COMPETENCIAS = "/api/competencias";
const claveLista = (idInscripcion: number) => `/api/inscripciones/${idInscripcion}/jugadores`;
const deCompetencia = (id: number) => ({ params: { path: { id_competencia: id } } });
const deInscripcion = (id: number) => ({ params: { path: { id_inscripcion: id } } });

/** El catalogo de categorias, comun a todas las competencias. */
export function useCategorias() {
  return useSWR<Categoria[], ErrorApi>(CLAVE_CATEGORIAS, () => pedir(api.GET("/api/categorias")));
}

/** Las competencias, cada una con las categorias que juega. */
export function useCompetencias() {
  return useSWR<Competencia[], ErrorApi>(CLAVE_COMPETENCIAS, async () => {
    const competencias = await pedir(api.GET("/api/competencias"));
    // shortcut: un pedido por competencia; alcanza para las de un club. Si crecen, que la API las mande juntas
    return Promise.all(
      competencias.map(async (competencia) => ({
        ...competencia,
        categorias: await pedir(
          api.GET("/api/competencias/{id_competencia}/categorias", deCompetencia(competencia.idCompetencia)),
        ),
      })),
    );
  });
}

/** Los jugadores de la lista de buena fe de una inscripcion. Con `null` no pide nada: todavia no hay una elegida. */
export function useLista(idInscripcion: number | null) {
  return useSWR<Jugador[], ErrorApi>(idInscripcion === null ? null : claveLista(idInscripcion), () =>
    pedir(api.GET("/api/inscripciones/{id_inscripcion}/jugadores", deInscripcion(idInscripcion!))),
  );
}

/** Lo que cambia el catalogo de categorias. */
export function useAccionesCategorias() {
  const { mutate } = useSWRConfig();
  return {
    crear: async (nombre: string) => {
      await pedir(api.POST("/api/categorias", { body: { nombre } }));
      await mutate(CLAVE_CATEGORIAS);
    },
    eliminar: async (idCategoria: number) => {
      await pedir(api.DELETE("/api/categorias/{id_categoria}", { params: { path: { id_categoria: idCategoria } } }));
      await mutate(CLAVE_CATEGORIAS);
    },
  };
}

/** Lo que cambia las competencias. */
export function useAccionesCompetencias() {
  const { mutate } = useSWRConfig();
  return {
    crear: async (competencia: CompetenciaNueva) => {
      await pedir(api.POST("/api/competencias", { body: competencia }));
      await mutate(CLAVE_COMPETENCIAS);
    },
    eliminar: async (idCompetencia: number) => {
      await pedir(api.DELETE("/api/competencias/{id_competencia}", deCompetencia(idCompetencia)));
      await mutate(CLAVE_COMPETENCIAS);
    },
    /** Deja exactamente estas categorias. Si una de las que se quitan tiene inscriptos, no cambia ninguna. */
    cambiarCategorias: async (idCompetencia: number, idCategorias: number[]) => {
      await pedir(
        api.PUT("/api/competencias/{id_competencia}/categorias", {
          ...deCompetencia(idCompetencia),
          body: { idCategorias },
        }),
      );
      await mutate(CLAVE_COMPETENCIAS);
    },
  };
}

/** Lo que cambia las inscripciones de un club y sus listas de buena fe. */
export function useAccionesInscripciones(idClub: number) {
  const { mutate } = useSWRConfig();
  return {
    inscribir: async (datos: Omit<InscripcionNueva, "idClub">): Promise<Inscripcion> => {
      const inscripcion = await pedir(api.POST("/api/inscripciones", { body: { ...datos, idClub } }));
      await mutate(claveInscripciones(idClub));
      return inscripcion;
    },
    darDeBaja: async (idInscripcion: number) => {
      await pedir(api.DELETE("/api/inscripciones/{id_inscripcion}", deInscripcion(idInscripcion)));
      await mutate(claveInscripciones(idClub));
    },
    /** Suma los que se pueda. Los que no entraron vuelven en `rechazados`, con el motivo. */
    agregarJugadores: async (idInscripcion: number, idJugadores: number[]) => {
      const { agregados = [], rechazados = [] } = await pedir(
        api.POST("/api/inscripciones/{id_inscripcion}/jugadores", {
          ...deInscripcion(idInscripcion),
          body: { idJugadores },
        }),
      );
      await mutate(claveLista(idInscripcion));
      return { agregados, rechazados };
    },
    quitarJugador: async (idInscripcion: number, idJugador: number) => {
      await pedir(
        api.DELETE("/api/inscripciones/{id_inscripcion}/jugadores/{id_jugador}", {
          params: { path: { id_inscripcion: idInscripcion, id_jugador: idJugador } },
        }),
      );
      await mutate(claveLista(idInscripcion));
    },
    vaciar: async (idInscripcion: number) => {
      await pedir(api.DELETE("/api/inscripciones/{id_inscripcion}/jugadores", deInscripcion(idInscripcion)));
      await mutate(claveLista(idInscripcion));
    },
  };
}

/** Los tres pasos para importar una lista. La API no recuerda nada entre uno y otro: el listado va y vuelve. */
export function useImportacionLista() {
  const { mutate } = useSWRConfig();
  return {
    /** Manda el archivo y vuelve su contenido. No toca la base. */
    leer: (archivo: File): Promise<Listado> => {
      const cuerpo = new FormData(); // un archivo no entra en un JSON: va como en un formulario
      cuerpo.append("archivo", archivo);
      return pedir(
        api.POST("/api/importacion/listas/lectura", {
          body: { archivo: archivo.name }, // solo para los tipos: lo que viaja es `cuerpo`
          bodySerializer: () => cuerpo,
        }),
      );
    },
    /** Que pasaria al confirmar. Tampoco guarda nada. */
    previsualizar: (listado: Listado, destino: Destino): Promise<VistaPrevia> =>
      pedir(api.POST("/api/importacion/listas/vista-previa", { body: { listado, ...destino } })),
    confirmar: async (importacion: ImportacionLista): Promise<ResultadoImportacion> => {
      const resultado = await pedir(api.POST("/api/importacion/listas", { body: importacion }));
      await mutate(() => true); // puede crear club, jugadores, inscripcion y categoria: se vuelve a pedir todo
      return resultado;
    },
  };
}
