"use client";

import { Upload } from "lucide-react";
import Link from "next/link";
import { useRef, useState } from "react";
import useSWR from "swr";

import { AvisoError } from "@/components/aviso-error";
import { Pagina } from "@/components/pagina";
import { Selector } from "@/components/selector";
import { ContenidoVistaPrevia } from "@/components/torneos/contenido-vista-previa";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAccion } from "@/lib/api/accion";
import type { Club } from "@/lib/api/clubes";
import type { ErrorApi } from "@/lib/api/errores";
import {
  type Listado,
  type ResultadoImportacion,
  useCategorias,
  useCompetencias,
  useImportacionLista,
  type VistaPrevia,
} from "@/lib/api/torneos";

/** Un archivo ya leido por la API. Todavia no se guardo nada. */
export interface ArchivoLeido {
  nombre: string;
  listado: Listado;
}

/** El boton "Importar desde archivo": elige un Excel o PDF, lo lee y avisa. Si no se puede leer, muestra por que. */
export function BotonImportar({ alLeer }: { alLeer: (archivo: ArchivoLeido) => void }) {
  const entrada = useRef<HTMLInputElement>(null);
  const { leer } = useImportacionLista();
  const { fallo, enCurso, ejecutar } = useAccion();

  return (
    <div className="space-y-2">
      <Button variant="outline" disabled={enCurso} onClick={() => entrada.current?.click()}>
        <Upload aria-hidden />
        Importar desde archivo
      </Button>
      <input
        ref={entrada}
        type="file"
        accept=".xlsx,.pdf"
        aria-label="Archivo de la lista"
        hidden
        disabled={enCurso}
        onChange={async (evento) => {
          const archivo = evento.target.files?.[0];
          // Sin vaciarlo, elegir otra vez el mismo archivo (ya corregido) no dispara el cambio
          evento.target.value = "";
          if (!archivo) return;
          await ejecutar("No se pudo leer el archivo", async () =>
            alLeer({ nombre: archivo.name, listado: await leer(archivo) }),
          );
        }}
      />
      {fallo && <AvisoError {...fallo} />}
    </div>
  );
}

interface VistaPreviaProps {
  archivo: ArchivoLeido;
  club: Club;
  /** La competencia y categoria de la lista que se estaba viendo, para proponerlas como destino. */
  sugerido?: { idCompetencia: number; idCategoria: number };
  /** Vuelve a las listas. Con `resultado`, si se importo; sin nada, si se descarto. */
  cerrar: (resultado?: ResultadoImportacion) => void;
}

/** La vista previa. Ocupa toda la pantalla, en lugar de las listas. */
export function VistaPreviaLista({ archivo, club, sugerido, cerrar }: VistaPreviaProps) {
  const { listado } = archivo;
  const competencias = useCompetencias();
  const categorias = useCategorias();
  const { previsualizar } = useImportacionLista();
  // Se copia una vez: si al importar cambia lo sugerido, el destino no se tiene que mover
  const [elegido, setElegido] = useState<{ idCompetencia?: number; idCategoria?: number }>({ ...sugerido });
  const [idClub, setIdClub] = useState<number | null>(null);
  const [confirmando, setConfirmando] = useState(false);

  const idCompetencia = elegido.idCompetencia ?? competencias.data?.[0]?.idCompetencia;
  const idCategoria = elegido.idCategoria ?? categorias.data?.[0]?.idCategoria;
  const competencia = competencias.data?.find((c) => c.idCompetencia === idCompetencia);
  const categoria = categorias.data?.find((c) => c.idCategoria === idCategoria);
  const destino = competencia && categoria && { idCompetencia: idCompetencia!, idCategoria: idCategoria!, idClub };

  // El destino va en la clave: la respuesta de un destino anterior que llega tarde no pisa a la nueva
  const vista = useSWR<VistaPrevia, ErrorApi>(
    destino ? ["vista-previa-lista", listado, destino] : null,
    () => previsualizar(listado, destino!),
    // Al confirmar se revalida todo: pedir esta otra vez mostraria lo ya importado antes de cerrar
    { revalidateOnFocus: false, revalidateOnReconnect: false, isPaused: () => confirmando },
  );

  const descartar = (
    <Button variant="ghost" disabled={confirmando} onClick={() => cerrar()}>
      Descartar
    </Button>
  );

  function contenido() {
    const errorCatalogo = competencias.error ?? categorias.error;
    if (errorCatalogo) {
      return (
        <>
          <AvisoError
            titulo="No se pudieron cargar las competencias y categorías"
            error={errorCatalogo}
            alReintentar={() => void Promise.all([competencias.mutate(), categorias.mutate()])}
          />
          {descartar}
        </>
      );
    }
    if (!competencias.data || !categorias.data) return <Skeleton className="h-64" />;
    if (competencias.data.length === 0 || categorias.data.length === 0) {
      return (
        <>
          <p>
            Creá al menos una{" "}
            <Link href="/competencias" className="font-bold underline">
              competencia
            </Link>{" "}
            y una{" "}
            <Link href="/categorias" className="font-bold underline">
              categoría
            </Link>{" "}
            antes de importar una lista.
          </p>
          {descartar}
        </>
      );
    }
    return (
      <>
        <h2 className="font-semibold">Se carga en</h2>
        <div className="grid gap-3 md:grid-cols-3">
          <Selector
            etiqueta="Competencia"
            disabled={confirmando}
            value={idCompetencia}
            onChange={(e) => setElegido((antes) => ({ ...antes, idCompetencia: Number(e.target.value) }))}
            opciones={competencias.data.map((c) => ({ valor: c.idCompetencia, texto: `${c.nombre} (${c.anio})` }))}
          />
          <Selector
            etiqueta="Categoría"
            disabled={confirmando}
            value={idCategoria}
            onChange={(e) => setElegido((antes) => ({ ...antes, idCategoria: Number(e.target.value) }))}
            opciones={categorias.data.map((c) => ({ valor: c.idCategoria, texto: c.nombre }))}
          />
          <Selector
            etiqueta="Club"
            disabled={confirmando}
            value={idClub ?? "archivo"}
            onChange={(e) => setIdClub(e.target.value === "archivo" ? null : Number(e.target.value))}
            opciones={[
              { valor: "archivo", texto: `Del archivo: ${listado.club}` },
              { valor: club.idClub, texto: `Club activo: ${club.nombre}` },
            ]}
          />
        </div>
        {vista.error ? (
          <>
            <AvisoError
              titulo="No se pudo armar la vista previa"
              error={vista.error}
              alReintentar={() => void vista.mutate()}
            />
            {descartar}
          </>
        ) : !vista.data || !competencia || !categoria ? (
          <>
            <Skeleton className="h-64" />
            {descartar}
          </>
        ) : (
          <ContenidoVistaPrevia
            // Las elecciones son de un destino: los candidatos dependen del club
            key={`${idCompetencia}-${idCategoria}-${idClub}`}
            listado={listado}
            destino={destino!}
            competencia={competencia}
            categoria={categoria}
            vista={vista.data}
            actualizando={vista.isValidating}
            alConfirmando={setConfirmando}
            descartar={descartar}
            cerrar={cerrar}
          />
        )}
      </>
    );
  }

  return (
    <Pagina
      titulo="Importar lista de buena fe"
      subtitulo={`Vista previa de ${archivo.nombre}: todavía no se guardó nada`}
    >
      <p className="text-muted-foreground">
        El archivo es de: {listado.club} · {listado.categoria} · {listado.competencia} ({listado.anio})
      </p>
      {contenido()}
    </Pagina>
  );
}
