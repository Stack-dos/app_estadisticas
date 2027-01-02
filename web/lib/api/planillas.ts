"use client";

import { useSWRConfig } from "swr";

import { conArchivo } from "@/lib/api/archivo";
import { api, pedir } from "@/lib/api/cliente";
import type { components } from "@/lib/api/esquema";

export type Planilla = components["schemas"]["PlanillaPartidoDTO"];
export type EquipoPlanilla = components["schemas"]["EquipoPlanillaDTO"];
export type Diferencia = components["schemas"]["Diferencia"];
export type VistaPreviaPlanilla = components["schemas"]["PreviewImportacionPartidoDTO"];
export type ImportacionPlanilla = components["schemas"]["ImportarPlanillaPedido"];
export type ReporteImportacion = components["schemas"]["IngestReportDTO"];

/**
 * Los pasos para importar planillas de partido. La API no recuerda nada entre uno y otro: la planilla va y vuelve.
 *
 * Cada archivo viaja solo, en su pedido: la web del Hito 5 tiene un limite de tamaño por pedido.
 */
export function useImportacionPlanillas() {
  const { mutate } = useSWRConfig();
  return {
    /** Manda un archivo y vuelve su contenido, con lo que no coincide con su fila TOTALES. No toca la base. */
    leer: (archivo: File) => pedir(api.POST("/api/importacion/planillas/lectura", conArchivo(archivo))),
    /** La misma planilla, con TOTALES igual a la suma de los jugadores. */
    recalcular: (planilla: Planilla) => pedir(api.POST("/api/importacion/planillas/recalculo", { body: planilla })),
    /** Para cada planilla, la posicion de una anterior que es el mismo partido, o `null`. */
    buscarRepetidas: (planillas: Planilla[]) =>
      pedir(api.POST("/api/importacion/planillas/repetidas", { body: planillas })),
    /** Que pasaria al confirmar. Tampoco guarda nada. */
    previsualizar: (pedido: components["schemas"]["VistaPreviaPlanillaPedido"]) =>
      pedir(api.POST("/api/importacion/planillas/vista-previa", { body: pedido })),
    /** Guarda un partido, todo o nada. Despues hay que llamar a `refrescar`: una tanda lo hace una sola vez. */
    confirmar: (pedido: ImportacionPlanilla) => pedir(api.POST("/api/importacion/planillas", { body: pedido })),
    /** Importar puede crear clubes, jugadores, inscripciones y categorias: se vuelve a pedir todo. */
    refrescar: () => mutate(() => true),
  };
}
