"use client";

import { Check } from "lucide-react";
import { useState } from "react";
import useSWR from "swr";

import { AvisoError } from "@/components/aviso-error";
import { Casilla } from "@/components/casilla";
import { SelectoresDestino } from "@/components/importacion/selectores-destino";
import { type Archivo, type DestinoTanda, diferenciasDeDestino } from "@/components/importacion/tanda";
import { Pagina } from "@/components/pagina";
import { leerPeriodos, PERIODOS_VACIOS, PuntosPorCuarto } from "@/components/partidos/puntos-por-cuarto";
import { ESTADISTICAS } from "@/components/partidos/tablas-estadisticas";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { type Elegidos, FilaAmbiguo, resolver } from "@/components/torneos/fila-ambiguo";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAccion } from "@/lib/api/accion";
import { type ErrorApi, errorDeDato } from "@/lib/api/errores";
import {
  type EquipoPlanilla,
  type ImportacionPlanilla,
  type Planilla,
  type ReporteImportacion,
  useImportacionPlanillas,
  type VistaPreviaPlanilla,
} from "@/lib/api/planillas";
import type { Categoria, Competencia } from "@/lib/api/torneos";
import { textoMinutos } from "@/lib/minutos";
import { cantidad } from "@/lib/texto";

interface Props {
  archivo: Archivo & { planilla: Planilla };
  destino: DestinoTanda;
  competencias: readonly Competencia[];
  categorias: readonly Categoria[];
  cambiarDestino: (cambio: Partial<DestinoTanda>) => void;
  /** Guarda este partido. Si falla, el error se muestra aca. */
  alConfirmar: (pedido: ImportacionPlanilla) => Promise<ReporteImportacion | void>;
  /** Cierra sin guardar. Dice si el partido ya estaba, para que la tanda lo cuente bien. */
  alDescartar: (yaCargado: boolean) => void;
  alVolver: () => void;
}

/** La vista previa de un partido: que se va a crear y que falta decidir. Todavia no se guardo nada. */
export function RevisionPlanilla({ archivo, destino, competencias, categorias, ...props }: Props) {
  const { planilla } = archivo;
  const { previsualizar } = useImportacionPlanillas();
  const { fallo, enCurso, ejecutar } = useAccion();
  const [invertir, setInvertir] = useState(false);
  const [periodos, setPeriodos] = useState(PERIODOS_VACIOS); // en el orden del archivo: invertir no mezcla los puntos
  const [elegidos, setElegidos] = useState<{ clave: string; local: Elegidos; visitante: Elegidos } | null>(null);

  const { idCompetencia, idCategoria, fecha } = destino;
  const vista = useSWR<VistaPreviaPlanilla, ErrorApi>(
    ["vista-previa-planilla", planilla, idCompetencia, idCategoria, fecha, invertir],
    () => previsualizar({ planilla, idCompetencia, idCategoria, fecha: fecha || null, invertir }),
    // Al confirmar se revalida todo: pedir esta otra vez la mostraria como ya cargada antes de cerrar
    { revalidateOnFocus: false, revalidateOnReconnect: false, isPaused: () => enCurso },
  );

  // Lo elegido vale para un destino: los candidatos cambian con el. Si no es de este, se empieza de cero
  const clave = `${idCompetencia}-${idCategoria}-${invertir}`;
  const { local: enLocal, visitante: enVisitante } =
    elegidos?.clave === clave ? elegidos : { local: {}, visitante: {} };

  const competencia = competencias.find((c) => c.idCompetencia === idCompetencia);
  const categoria = categorias.find((c) => c.idCategoria === idCategoria);
  const avisos = competencia && categoria ? diferenciasDeDestino(planilla, competencia, categoria) : [];
  const [local, visitante] = invertir
    ? [planilla.visitante, planilla.local]
    : [planilla.local, planilla.visitante];

  const datos = vista.data;
  const resueltos = datos && [
    resolver(datos.local.ambiguos, enLocal),
    resolver(datos.visitante.ambiguos, enVisitante),
  ];
  const ambiguos = datos ? datos.local.ambiguos.length + datos.visitante.ambiguos.length : 0;
  const faltan = resueltos ? ambiguos - resueltos.reduce((suma, r) => suma + Object.keys(r).length, 0) : 0;
  const bloqueada = Boolean(datos && (datos.ya_cargado || datos.diferencias.length > 0));
  const estado = !datos
    ? ""
    : bloqueada
      ? "No se puede importar"
      : faltan
        ? `Falta resolver ${cantidad(faltan, "nombre")}`
        : "Lista para importar";

  const confirmar = () =>
    ejecutar("No se pudo importar el partido", async () => {
      if (!fecha) throw errorDeDato("Indicá la fecha del partido: la planilla no la trae.");
      const cuartos = leerPeriodos(
        periodos,
        [planilla.local.club, planilla.visitante.club],
        [planilla.local.totales.puntos, planilla.visitante.totales.puntos],
      );
      if ("error" in cuartos) throw errorDeDato(cuartos.error);
      await props.alConfirmar({
        planilla,
        idCompetencia,
        idCategoria,
        fecha,
        invertir,
        resoluciones_local: resueltos![0],
        resoluciones_visitante: resueltos![1],
        cuartos: cuartos.pares.map(([a, b]) => (invertir ? [b, a] : [a, b])),
      });
    });

  return (
    <Pagina
      titulo="Importar planilla"
      subtitulo={`Vista previa de ${archivo.nombre}: todavía no se guardó nada`}
      acciones={
        <Button variant="ghost" disabled={enCurso} onClick={props.alVolver}>
          Volver a los archivos
        </Button>
      }
    >
      <p className="text-muted-foreground">
        El archivo es de: {planilla.local.club} vs {planilla.visitante.club} · {planilla.categoria} ·{" "}
        {planilla.competencia} ({planilla.anio})
      </p>
      <section className="space-y-4 rounded-xl bg-card p-6">
        <h2 className="text-xl font-extrabold">Se carga en</h2>
        <SelectoresDestino
          destino={destino}
          competencias={competencias}
          categorias={categorias}
          deshabilitado={enCurso}
          cambiar={props.cambiarDestino}
        />
        <div className="flex flex-wrap items-center gap-x-6">
          <p className="font-semibold">
            Local: {local.club} · Visitante: {visitante.club}
          </p>
          <Casilla disabled={enCurso} checked={invertir} onChange={(evento) => setInvertir(evento.target.checked)}>
            Invertir local y visitante
          </Casilla>
        </div>
      </section>

      {datos?.ya_cargado && (
        <p role="alert" className="rounded-xl bg-destructive/20 px-5 py-4 font-medium text-destructive">
          Este partido ya está cargado: mismos clubes, fecha, resultado, competencia y categoría.
        </p>
      )}
      {avisos.length > 0 && (
        <div className="rounded-xl bg-aviso px-5 py-4 font-medium text-aviso-foreground">
          <p>Revisá el destino antes de confirmar:</p>
          <ul className="list-inside list-disc">
            {avisos.map((aviso) => (
              <li key={aviso}>{aviso}</li>
            ))}
          </ul>
        </div>
      )}
      {vista.error && (
        <AvisoError
          titulo="No se pudo armar la vista previa"
          error={vista.error}
          alReintentar={() => void vista.mutate()}
        />
      )}
      {!datos && !vista.error && <Skeleton className="h-40" />}
      {datos && (
        <>
          <Creaciones vista={datos} />
          {(["local", "visitante"] as const).map((lado) => {
            const { ambiguos: dudosos, nombre_club } = datos[lado];
            return (
              dudosos.length > 0 && (
                <section key={lado} className="space-y-3">
                  <h2 className="font-semibold">Por resolver en {nombre_club}: hay más de un jugador posible</h2>
                  {dudosos.map((ambiguo) => (
                    <FilaAmbiguo
                      key={ambiguo.indice}
                      ambiguo={ambiguo}
                      deshabilitado={enCurso}
                      valor={(lado === "local" ? enLocal : enVisitante)[ambiguo.indice] ?? ""}
                      alElegir={(valor) => {
                        const antes = { clave, local: enLocal, visitante: enVisitante };
                        setElegidos({ ...antes, [lado]: { ...antes[lado], [ambiguo.indice]: valor } });
                      }}
                    />
                  ))}
                </section>
              )
            );
          })}
        </>
      )}

      <PuntosPorCuarto
        equipos={[planilla.local.club, planilla.visitante.club]}
        periodos={periodos}
        alCambiar={setPeriodos}
      />
      {fallo && <AvisoError {...fallo} />}
      <div className="flex flex-wrap items-center gap-4">
        <Button
          disabled={!datos || vista.isValidating || bloqueada || faltan > 0 || enCurso}
          onClick={() => void confirmar()}
        >
          <Check aria-hidden />
          Confirmar importación
        </Button>
        <Button variant="ghost" disabled={enCurso} onClick={() => props.alDescartar(Boolean(datos?.ya_cargado))}>
          Descartar
        </Button>
        <p role="status" className="font-semibold">
          {estado}
        </p>
      </div>

      <section className="space-y-4">
        <h2 className="text-xl font-extrabold">Boxscore tal como se leyó</h2>
        <TablaLeida equipo={local} />
        <TablaLeida equipo={visitante} />
      </section>
    </Pagina>
  );
}

/** Lo que se va a dar de alta junto con el partido. */
function Creaciones({ vista }: { vista: VistaPreviaPlanilla }) {
  const equipos = [vista.local, vista.visitante];
  const nuevos = vista.local.nuevos.length + vista.visitante.nuevos.length;
  const textos = [
    ...equipos.flatMap((equipo) => [
      equipo.creara_club && `Se creará el club «${equipo.nombre_club}» (sin vínculo con tu usuario).`,
      equipo.creara_inscripcion && `Se inscribirá a «${equipo.nombre_club}» con su lista de buena fe.`,
    ]),
    equipos.some((equipo) => equipo.habilitara_categoria) &&
      "Se habilitará esta categoría en la competencia elegida.",
    nuevos > 0 && `Jugadores que se dan de alta: ${nuevos}.`,
  ].filter((texto) => texto !== false);
  if (textos.length === 0) return null;
  return (
    <div className="rounded-xl bg-card px-5 py-4">
      {textos.map((texto) => (
        <p key={texto}>{texto}</p>
      ))}
    </div>
  );
}

type FilaLeida = EquipoPlanilla["totales"];

/** Lo que dice el archivo, sin tocar, con su fila TOTALES al final. */
function TablaLeida({ equipo }: { equipo: EquipoPlanilla }) {
  const columnas: Columna<FilaLeida>[] = [
    { titulo: "N.º", celda: (fila) => fila.dorsal ?? "", numerica: true },
    { titulo: "Jugador", celda: (fila) => <span className="font-bold">{fila.nombre}</span> },
    { titulo: "Min", celda: (fila) => textoMinutos(fila.minutos), numerica: true },
    ...ESTADISTICAS,
  ];
  const filas = [...equipo.jugadores, equipo.totales];
  return (
    <div className="space-y-2">
      <h3 className="font-semibold text-muted-foreground">{equipo.club}</h3>
      <TablaDatos
        nombre={`Boxscore de ${equipo.club}`}
        columnas={columnas}
        filas={filas}
        clave={(fila) => filas.indexOf(fila)} // el archivo no trae un id, y dos jugadores pueden llamarse igual
        vacio={{ mensaje: "" }}
      />
    </div>
  );
}
