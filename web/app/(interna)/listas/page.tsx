"use client";

import Link from "next/link";
import { type ReactNode, useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Confirmacion } from "@/components/dialogo";
import { Pagina } from "@/components/pagina";
import { Selector } from "@/components/selector";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { HabilitarJugadores } from "@/components/torneos/habilitar-jugadores";
import { type ArchivoLeido, BotonImportar, VistaPreviaLista } from "@/components/torneos/importar-lista";
import { PestanasTorneos } from "@/components/torneos/pestanas";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAccion } from "@/lib/api/accion";
import { type Club, useInscripciones, usePlantel } from "@/lib/api/clubes";
import type { Jugador } from "@/lib/api/jugadores";
import { useSesion } from "@/lib/api/sesion";
import {
  type Categoria,
  type Competencia,
  type Inscripcion,
  type ResultadoImportacion,
  useAccionesInscripciones,
  useCategorias,
  useCompetencias,
  useLista,
} from "@/lib/api/torneos";

const SIN_INSCRIPCIONES = "Tu club todavía no está inscripto en ningún torneo, y cada inscripción tiene su lista.";
const LISTA_VACIA =
  "Esta lista todavía no tiene jugadores. Marcalos en «Habilitar jugadores» o importá el archivo de la liga.";

/** Las listas de buena fe del club activo: ver, habilitar, quitar, importar. Es la pantalla de Flet `lista_buena_fe_screen.py`. */
export default function Listas() {
  const club = useSesion().data?.club_activo;
  if (!club) return null; // el marco ya lleva a elegir uno
  return <Pantalla club={club} />;
}

function Pantalla({ club }: { club: Club }) {
  const [idElegida, setIdElegida] = useState<number | null>(null);
  const [archivo, setArchivo] = useState<ArchivoLeido | null>(null);
  const [importado, setImportado] = useState<ResultadoImportacion | null>(null);
  const inscripciones = useInscripciones(club.idClub);
  const competencias = useCompetencias();
  const categorias = useCategorias();

  // Si la elegida ya no existe (se dio de baja), se muestra la primera.
  const inscripcion = inscripciones.data?.find((i) => i.idInscripcion === idElegida) ?? inscripciones.data?.[0];

  if (archivo) {
    return (
      <VistaPreviaLista
        archivo={archivo}
        club={club}
        sugerido={inscripcion && { idCompetencia: inscripcion.idCompetencia, idCategoria: inscripcion.idCategoria }}
        cerrar={(resultado) => {
          setArchivo(null);
          if (!resultado) return;
          setImportado(resultado);
          if (resultado.id_club === club.idClub) setIdElegida(resultado.id_inscripcion);
        }}
      />
    );
  }

  let contenido: ReactNode;
  const error = inscripciones.error ?? competencias.error ?? categorias.error;
  if (error) {
    const reintentar = () => {
      void inscripciones.mutate();
      void competencias.mutate();
      void categorias.mutate();
    };
    contenido = <AvisoError titulo="No se pudieron cargar las listas" error={error} alReintentar={reintentar} />;
  } else if (!inscripciones.data || !competencias.data || !categorias.data) {
    contenido = <Skeleton className="h-64" />;
  } else if (!inscripcion) {
    contenido = (
      <div className="flex flex-col items-start gap-4 rounded-xl bg-card p-6">
        <p className="text-muted-foreground">{SIN_INSCRIPCIONES}</p>
        <Button asChild>
          <Link href="/inscripciones">Ir a Inscripciones</Link>
        </Button>
      </div>
    );
  } else {
    const [todas, competenciasCargadas, categoriasCargadas] = [inscripciones.data, competencias.data, categorias.data];
    contenido = (
      <>
        <Selector
          etiqueta="Inscripción"
          className="max-w-xl"
          value={inscripcion.idInscripcion}
          onChange={(evento) => setIdElegida(Number(evento.target.value))}
          opciones={todas.map((i) => ({
            valor: i.idInscripcion,
            texto: textoInscripcion(i, competenciasCargadas, categoriasCargadas),
          }))}
        />
        {/* Con otra inscripcion se arma de nuevo: no arrastra lo marcado ni el error de la anterior */}
        <Detalle key={inscripcion.idInscripcion} club={club} inscripcion={inscripcion} />
      </>
    );
  }

  return (
    <Pagina
      titulo="Listas de buena fe"
      subtitulo={`Quiénes pueden jugar cada torneo por ${club.nombre}`}
      acciones={
        <BotonImportar
          alLeer={(nuevo) => {
            setArchivo(nuevo);
            setImportado(null);
          }}
        />
      }
    >
      <PestanasTorneos />
      {importado && (
        <p role="status" className="rounded-xl bg-exito px-4 py-3 font-semibold text-exito-foreground">
          {resumenImportacion(importado)}
        </p>
      )}
      {contenido}
    </Pagina>
  );
}

/** Lo que se ve en el desplegable: "Apertura (2026) — U13". */
function textoInscripcion(inscripcion: Inscripcion, competencias: Competencia[], categorias: Categoria[]) {
  const competencia = competencias.find((c) => c.idCompetencia === inscripcion.idCompetencia);
  const categoria = categorias.find((c) => c.idCategoria === inscripcion.idCategoria);
  const nombreCompetencia = competencia ? `${competencia.nombre} (${competencia.anio})` : "Competencia desconocida";
  return `${nombreCompetencia} — ${categoria?.nombre ?? "Categoría desconocida"}`;
}

/** Un resumen de una linea de lo que guardo la importacion. */
function resumenImportacion(resultado: ResultadoImportacion) {
  const detalles = [`${resultado.jugadores_agregados_a_lista.length} agregados a la lista`];
  if (resultado.jugadores_creados.length) detalles.push(`${resultado.jugadores_creados.length} nuevos`);
  if (resultado.jugadores_revinculados.length) detalles.push(`${resultado.jugadores_revinculados.length} revinculados`);
  if (resultado.jugadores_ya_en_lista.length) detalles.push(`${resultado.jugadores_ya_en_lista.length} ya estaban`);
  if (resultado.ausentes_en_archivo.length)
    detalles.push(`${resultado.ausentes_en_archivo.length} ausentes conservados`);
  return `Importación completada para ${resultado.nombre_club}: ${detalles.join(", ")}.`;
}

/** La lista de una inscripcion y el panel para sumarle jugadores. */
function Detalle({ club, inscripcion }: { club: Club; inscripcion: Inscripcion }) {
  const { idInscripcion } = inscripcion;
  const lista = useLista(idInscripcion);
  const plantel = usePlantel(club.idClub);
  const { quitarJugador, vaciar, darDeBaja } = useAccionesInscripciones(club.idClub);
  const { fallo, enCurso, ejecutar } = useAccion();

  const error = lista.error ?? plantel.error;
  if (error) {
    const reintentar = () => {
      void lista.mutate();
      void plantel.mutate();
    };
    return <AvisoError titulo="No se pudo cargar la lista" error={error} alReintentar={reintentar} />;
  }
  if (!lista.data || !plantel.data) return <Skeleton className="h-64" />;

  const jugadores = lista.data;
  const columnas: Columna<Jugador>[] = [
    { titulo: "Jugador", celda: (jugador) => <span className="font-bold">{jugador.nombre_completo}</span> },
    { titulo: "Año", celda: (jugador) => jugador.anioNacimiento ?? "—", numerica: true },
    {
      titulo: "Acciones",
      celda: (jugador) => (
        <Button
          variant="ghost"
          className="text-destructive"
          disabled={enCurso}
          aria-label={`Quitar a ${jugador.nombre_completo}`}
          onClick={() => ejecutar("No se pudo quitar al jugador", () => quitarJugador(idInscripcion, jugador.id))}
        >
          Quitar
        </Button>
      ),
      numerica: true,
    },
  ];

  return (
    <div className="grid items-start gap-5 lg:grid-cols-[1fr_24rem]">
      <div className="space-y-4">
        {fallo && <AvisoError {...fallo} />}
        <TablaDatos
          nombre="Jugadores habilitados"
          columnas={columnas}
          filas={jugadores}
          clave={(jugador) => jugador.id}
          vacio={{ mensaje: LISTA_VACIA }}
        />
        <div className="flex flex-wrap gap-2.5">
          {jugadores.length > 0 && (
            <Confirmacion
              titulo="Vaciar lista de buena fe"
              descripcion="¿Querés quitar a todos los jugadores habilitados de esta lista?"
              boton="Vaciar lista"
              siFalla="No se pudo vaciar la lista"
              alConfirmar={() => vaciar(idInscripcion)}
              disparador={
                <Button variant="ghost" className="text-destructive">
                  Vaciar lista
                </Button>
              }
            />
          )}
          <Confirmacion
            titulo="Dar de baja inscripción"
            descripcion="¿Querés dar de baja esta inscripción y eliminar su lista de buena fe?"
            boton="Dar de baja"
            siFalla="No se pudo dar de baja la inscripción"
            alConfirmar={() => darDeBaja(idInscripcion)}
            disparador={
              <Button variant="ghost" className="text-destructive">
                Dar de baja inscripción
              </Button>
            }
          />
        </div>
      </div>
      <HabilitarJugadores
        idClub={club.idClub}
        idInscripcion={idInscripcion}
        plantel={plantel.data}
        lista={jugadores}
      />
    </div>
  );
}
