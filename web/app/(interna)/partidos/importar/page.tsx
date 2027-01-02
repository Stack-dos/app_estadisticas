"use client";

import { ListChecks, Upload } from "lucide-react";
import Link from "next/link";
import { useRef, useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Casilla } from "@/components/casilla";
import { RevisionPlanilla } from "@/components/importacion/revision-planilla";
import { SelectoresDestino } from "@/components/importacion/selectores-destino";
import { TablaTanda } from "@/components/importacion/tabla-tanda";
import { type Archivo, type DestinoTanda, resumenTanda, sugerirDestino } from "@/components/importacion/tanda";
import { Pagina } from "@/components/pagina";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAccion } from "@/lib/api/accion";
import { ErrorApi, errorDeDato } from "@/lib/api/errores";
import {
  type ImportacionPlanilla,
  type Planilla,
  type ReporteImportacion,
  useImportacionPlanillas,
} from "@/lib/api/planillas";
import { type Categoria, type Competencia, useCategorias, useCompetencias } from "@/lib/api/torneos";

const CAUSA_TOTALES = "La planilla no coincide con su fila TOTALES.";
const CAUSA_RECALCULADA = "TOTALES recalculados por la app con la suma de los jugadores.";
const YA_CARGADO = "PartidoYaCargadoError";

/** Importar una o varias planillas de partido (US-217 y US-207). No pide club activo: pueden ser de dos clubes ajenos. */
export default function ImportarPlanillas() {
  const competencias = useCompetencias();
  const categorias = useCategorias();
  const error = competencias.error ?? categorias.error;
  if (competencias.data?.length && categorias.data?.length) {
    return <Importacion competencias={competencias.data} categorias={categorias.data} />;
  }
  return (
    <Pagina quieta titulo="Importar planilla">
      {error ? (
        <AvisoError
          titulo="No se pudieron cargar las competencias y categorías"
          error={error}
          alReintentar={() => void Promise.all([competencias.mutate(), categorias.mutate()])}
        />
      ) : !competencias.data || !categorias.data ? (
        <Skeleton className="h-64" />
      ) : (
        <p className="rounded-xl bg-card p-6">
          Creá al menos una{" "}
          <Link href="/competencias" className="font-bold underline">
            competencia
          </Link>{" "}
          y una{" "}
          <Link href="/categorias" className="font-bold underline">
            categoría
          </Link>{" "}
          antes de importar una planilla.
        </p>
      )}
    </Pagina>
  );
}

const resumenDe = ({ local, visitante }: ReporteImportacion, fecha: string) => {
  const nuevos = local.jugadores_creados.length + visitante.jugadores_creados.length;
  const total = local.ids_por_indice.length + visitante.ids_por_indice.length;
  return (
    `Partido importado: ${local.nombre_club} vs ${visitante.nombre_club}, ${fecha}. ` +
    `${total} jugadores: ${nuevos} nuevos y ${total - nuevos} que ya estaban.`
  );
};

function Importacion({ competencias, categorias }: { competencias: Competencia[]; categorias: Categoria[] }) {
  const entrada = useRef<HTMLInputElement>(null);
  const { leer, buscarRepetidas, previsualizar, recalcular, confirmar, refrescar } = useImportacionPlanillas();
  const { fallo, enCurso, ejecutar } = useAccion();
  const [tanda, setTanda] = useState<Archivo[]>([]);
  const [destino, setDestino] = useState<DestinoTanda | null>(null);
  const [enRevision, setEnRevision] = useState<number | null>(null);
  const [tildados, setTildados] = useState<number[]>([]);
  const [resultado, setResultado] = useState<string | null>(null);

  const cambiarDestino = (cambio: Partial<DestinoTanda>) => setDestino((antes) => antes && { ...antes, ...cambio });
  const actualizar = (id: number, cambio: Partial<Archivo>) =>
    setTanda((antes) => antes.map((archivo) => (archivo.id === id ? { ...archivo, ...cambio } : archivo)));

  /** Mira si los nombres de una planilla se reconocen solos o hay que resolver alguno. */
  async function clasificar(
    planilla: Planilla,
    { idCompetencia, idCategoria }: Pick<DestinoTanda, "idCompetencia" | "idCategoria">,
  ): Promise<Pick<Archivo, "estado" | "causa">> {
    try {
      const vista = await previsualizar({ planilla, idCompetencia, idCategoria, invertir: false });
      const dudas = vista.local.ambiguos.length + vista.visitante.ambiguos.length;
      return { estado: dudas > 0 ? "ambiguos" : "listo", causa: "" };
    } catch (error) {
      if (!(error instanceof ErrorApi)) throw error;
      return { estado: "fallo", causa: error.message };
    }
  }

  /** Lee los archivos de a uno. El que no se puede leer queda con su causa y no frena a los demas. */
  async function cargar(archivos: File[]) {
    setResultado(null);
    setTildados([]);
    const nueva: Archivo[] = archivos.map(({ name }, id) => ({
      id,
      nombre: name,
      estado: "leyendo",
      causa: "",
      planilla: null,
      diferencias: [],
    }));
    setTanda(nueva);
    const anotar = (id: number, cambio: Partial<Archivo>) => {
      Object.assign(nueva[id], cambio);
      actualizar(id, cambio);
    };

    for (const [id, archivo] of archivos.entries()) {
      try {
        const { planilla, diferencias } = await leer(archivo);
        anotar(id, { planilla, diferencias });
      } catch (error) {
        if (!(error instanceof ErrorApi)) throw error;
        anotar(id, { estado: "rechazado", causa: error.message });
      }
    }

    const leidos = nueva.flatMap((archivo) => (archivo.planilla ? [{ ...archivo, planilla: archivo.planilla }] : []));
    if (leidos.length === 0) return;
    // La primera planilla propone el destino. Si ya se eligio uno, se respeta
    const elegido = destino ?? { fecha: "", ...sugerirDestino(leidos[0].planilla, competencias, categorias) };
    setDestino(elegido);

    // El Excel y el PDF del mismo partido: en la base todavia no hay ninguno, hay que compararlos entre si
    const sanos = leidos.filter((archivo) => archivo.diferencias.length === 0);
    let repetidas: (number | null)[] = [];
    if (sanos.length > 1) {
      try {
        repetidas = await buscarRepetidas(sanos.map((archivo) => archivo.planilla));
      } catch (error) {
        setTanda([]); // sin esto quedarian "Leyendo…" para siempre. El motivo lo muestra `ejecutar`
        throw error;
      }
    }
    for (const { id } of leidos.filter((archivo) => archivo.diferencias.length > 0)) {
      anotar(id, { estado: "totales", causa: CAUSA_TOTALES });
    }
    for (const [i, { id, planilla }] of sanos.entries()) {
      const previa = repetidas[i] ?? null;
      if (previa !== null) {
        anotar(id, { estado: "repetido", causa: `Es el mismo partido que ${sanos[previa].nombre}.` });
      } else {
        anotar(id, await clasificar(planilla, elegido));
      }
    }
    if (nueva.length === 1 && ["listo", "ambiguos"].includes(nueva[0].estado)) setEnRevision(0);
  }

  async function alRecalcular(archivo: Archivo) {
    const planilla = await recalcular(archivo.planilla!);
    const nuevo = await clasificar(planilla, destino!);
    actualizar(archivo.id, { planilla, diferencias: [], ...nuevo, causa: nuevo.causa || CAUSA_RECALCULADA });
  }

  const listos = tanda.filter((archivo) => archivo.estado === "listo");
  const aImportar = listos.filter((archivo) => tildados.includes(archivo.id));

  /** Cada partido va en su propio pedido, y se guarda entero o no se guarda. Si uno falla, sigue con los demas. */
  const importarTildados = () =>
    ejecutar("No se pudieron importar los partidos", async () => {
      if (!destino?.fecha) {
        throw errorDeDato(
          "Indicá la fecha para los partidos seleccionados: las planillas no la traen. Si no la sabés, poné una de esa temporada.",
        );
      }
      setResultado(null);
      let importados = 0;
      for (const { id, planilla } of aImportar) {
        try {
          await confirmar({ planilla: planilla!, ...destino, invertir: false });
          actualizar(id, { estado: "importado", causa: "" });
          importados += 1;
        } catch (error) {
          if (!(error instanceof ErrorApi)) throw error;
          actualizar(id, { estado: error.codigo === YA_CARGADO ? "yaCargado" : "fallo", causa: error.message });
        }
      }
      setTildados([]);
      setResultado(`Se importaron ${importados} de ${aImportar.length} partidos seleccionados.`);
      await refrescar();
    });

  function terminarRevision(cambio: Partial<Archivo>) {
    actualizar(enRevision!, cambio);
    setEnRevision(null);
  }

  async function confirmarRevisado(pedido: ImportacionPlanilla) {
    try {
      const reporte = await confirmar(pedido);
      await refrescar();
      setResultado(resumenDe(reporte, pedido.fecha));
      terminarRevision({ estado: "importado", causa: "" });
    } catch (error) {
      // No tiene arreglo desde la revision: queda como ya cargado y se sigue con los demas
      if (!(error instanceof ErrorApi) || error.codigo !== YA_CARGADO) throw error;
      terminarRevision({ estado: "yaCargado", causa: error.message });
    }
  }

  const revisado = tanda.find((archivo) => archivo.id === enRevision);
  if (revisado?.planilla && destino) {
    return (
      <RevisionPlanilla
        archivo={{ ...revisado, planilla: revisado.planilla }}
        destino={destino}
        competencias={competencias}
        categorias={categorias}
        cambiarDestino={cambiarDestino}
        alConfirmar={confirmarRevisado}
        alDescartar={(yaCargado) =>
          terminarRevision(
            yaCargado
              ? { estado: "yaCargado", causa: "Ya estaba en la base." }
              : { estado: "descartado", causa: "" },
          )
        }
        alVolver={() => setEnRevision(null)}
      />
    );
  }

  const resumen = resumenTanda(tanda);
  return (
    <Pagina quieta titulo="Importar planilla" subtitulo="Excel o PDF de Gesdeportiva (.xlsx, .pdf)">
      <p className="max-w-3xl text-muted-foreground">
        Elegí una o varias planillas de partido. Cada partido se revisa y se guarda por separado: vas a completar la
        fecha y resolver los nombres que se parezcan a jugadores que ya tenés.
      </p>
      <Button disabled={enCurso} onClick={() => entrada.current?.click()}>
        <Upload aria-hidden />
        Elegir planillas
      </Button>
      <input
        ref={entrada}
        type="file"
        multiple
        accept=".xlsx,.pdf"
        aria-label="Planillas de partido"
        hidden
        disabled={enCurso}
        onChange={(evento) => {
          const archivos = [...(evento.target.files ?? [])];
          evento.target.value = ""; // sin esto, elegir otra vez el mismo archivo no dispara el cambio
          if (archivos.length) void ejecutar("No se pudieron leer las planillas", () => cargar(archivos));
        }}
      />
      {fallo && <AvisoError {...fallo} />}
      {(resultado || resumen) && (
        <div role="status" className="rounded-xl bg-exito px-5 py-4 font-semibold text-exito-foreground">
          {resultado && <p>{resultado}</p>}
          {resumen && <p>{resumen}</p>}
        </div>
      )}
      {tanda.length > 0 && (
        <>
          {destino && (
            <SelectoresDestino
              destino={destino}
              competencias={competencias}
              categorias={categorias}
              deshabilitado={enCurso}
              cambiar={cambiarDestino}
            />
          )}
          {listos.length > 0 && (
            <div className="flex flex-wrap items-center gap-4">
              <Casilla
                disabled={enCurso}
                checked={aImportar.length === listos.length}
                onChange={(evento) => setTildados(evento.target.checked ? listos.map((archivo) => archivo.id) : [])}
              >
                Seleccionar todos los listos
              </Casilla>
              <Button
                variant="outline"
                disabled={enCurso || aImportar.length === 0}
                onClick={() => void importarTildados()}
              >
                <ListChecks aria-hidden />
                Importar seleccionados ({aImportar.length})
              </Button>
            </div>
          )}
          <TablaTanda
            tanda={tanda}
            tildados={tildados}
            deshabilitado={enCurso}
            alTildar={(id) =>
              setTildados((antes) => (antes.includes(id) ? antes.filter((otro) => otro !== id) : [...antes, id]))
            }
            alRevisar={(id) => {
              setEnRevision(id);
              window.scrollTo(0, 0); // la tabla puede ser larga: la revision arranca arriba
            }}
            alRecalcular={alRecalcular}
          />
        </>
      )}
    </Pagina>
  );
}
