"use client";

import { Check, Link2, ListPlus, type LucideIcon, UserPlus } from "lucide-react";
import { type ReactNode, useId, useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Casilla } from "@/components/casilla";
import { Selector } from "@/components/selector";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Button } from "@/components/ui/button";
import { useAccion } from "@/lib/api/accion";
import {
  type Categoria,
  type Competencia,
  type Destino,
  type Listado,
  type ResultadoImportacion,
  useImportacionLista,
  type VistaPrevia,
} from "@/lib/api/torneos";
import { cantidad, normalizar } from "@/lib/texto";

type Ambiguo = VistaPrevia["ambiguos"][number];
type Jugador = VistaPrevia["ausentes_en_archivo"][number];

const OTRO = "otro";

const etiquetaJugador = ({ nombre_completo, anioNacimiento }: Jugador) =>
  anioNacimiento === null ? nombre_completo : `${nombre_completo} (${anioNacimiento})`;

/**
 * Compara el titulo del archivo con el destino elegido. Es solo un aviso: Gesdeportiva nombra distinto la misma
 * categoria (`INFANTILES MIXTO` y `U13MX`), asi que una diferencia no siempre es un error.
 */
function diferencias(listado: Listado, competencia: Competencia, categoria: Categoria, club: string): string[] {
  return [
    ["club", listado.club, club],
    ["competencia", listado.competencia, competencia.nombre],
    ["año", listado.anio, String(competencia.anio)],
    ["categoría", listado.categoria, categoria.nombre],
  ]
    .filter(([, delArchivo, elegido]) => normalizar(delArchivo) !== normalizar(elegido))
    .map(([dato, delArchivo, elegido]) => `${dato}: el archivo dice «${delArchivo}» y elegiste «${elegido}»`);
}

/** Cuantos entran a la lista: los nuevos y los conocidos que todavia no estan en ella, sin contar dos veces. */
function cantidadAAgregar(vista: VistaPrevia, resoluciones: Record<number, number | null>): number {
  const ids = new Set(vista.existentes.filter((e) => !e.ya_en_lista).map((e) => e.jugador.id));
  let altas = vista.nuevos.length;
  for (const ambiguo of vista.ambiguos) {
    const elegido = resoluciones[ambiguo.indice];
    if (elegido === null) altas += 1;
    else if (!ambiguo.candidatos.some((c) => c.jugador.id === elegido && c.ya_en_lista)) ids.add(elegido);
  }
  return altas + ids.size;
}

interface Props {
  listado: Listado;
  destino: Destino;
  competencia: Competencia;
  categoria: Categoria;
  vista: VistaPrevia;
  /** La vista previa se esta volviendo a pedir: todavia no se puede confirmar. */
  actualizando: boolean;
  alConfirmando: (confirmando: boolean) => void;
  descartar: ReactNode;
  cerrar: (resultado: ResultadoImportacion) => void;
}

/** Lo que va a pasar en un destino, y lo que hay que decidir antes de confirmar. */
export function ContenidoVistaPrevia({ listado, destino, vista, ...props }: Props) {
  const { confirmar } = useImportacionLista();
  const { fallo, enCurso, ejecutar } = useAccion();
  const [elegidos, setElegidos] = useState<Record<number, string>>({});
  const [otros, setOtros] = useState<number[]>([]);

  const resoluciones: Record<number, number | null> = {};
  for (const { indice } of vista.ambiguos) {
    const valor = elegidos[indice];
    if (valor) resoluciones[indice] = valor === OTRO ? null : Number(valor);
  }
  const faltan = vista.ambiguos.length - Object.keys(resoluciones).length;
  const agregados = faltan ? 0 : cantidadAAgregar(vista, resoluciones) + otros.length;
  const estado = faltan
    ? `Falta resolver ${cantidad(faltan, "nombre")}`
    : agregados === 0
      ? "No hay jugadores para agregar"
      : `Se ${agregados === 1 ? "agrega" : "agregan"} ${cantidad(agregados, "jugador", "jugadores")} a la lista`;

  const avisos = diferencias(listado, props.competencia, props.categoria, vista.nombre_club);
  const creaciones = [
    vista.creara_club && `Se creará el club '${vista.nombre_club}' (sin vínculo con tu usuario).`,
    vista.habilitara_categoria && "Se habilitará esta categoría en la competencia seleccionada.",
    vista.creara_inscripcion && "Se creará la inscripción del club y su lista de buena fe.",
  ].filter((texto) => texto !== false);

  function alConfirmar() {
    void ejecutar("No se pudo importar la lista", async () => {
      props.alConfirmando(true);
      try {
        props.cerrar(await confirmar({ listado, ...destino, resoluciones, repetidos_son_otros: otros }));
      } finally {
        props.alConfirmando(false);
      }
    });
  }

  return (
    <>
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
      {creaciones.length > 0 && (
        <div className="rounded-xl bg-card px-5 py-4">
          {creaciones.map((texto) => (
            <p key={texto}>{texto}</p>
          ))}
        </div>
      )}
      <ul className="flex flex-wrap gap-2 font-semibold">
        {vista.ambiguos.length > 0 && (
          <li className="rounded-xl bg-aviso px-4 py-2 text-aviso-foreground">{faltan} por resolver</li>
        )}
        <li className="rounded-xl bg-accent px-4 py-2 text-accent-foreground">
          {cantidad(vista.nuevos.length, "nuevo")}
        </li>
        <li className="rounded-xl bg-secondary px-4 py-2 text-secondary-foreground">
          {cantidad(vista.existentes.length, "existente")}
        </li>
      </ul>
      {vista.ambiguos.length > 0 && (
        <>
          <h2 className="font-semibold">Por resolver: hay más de un jugador posible</h2>
          {vista.ambiguos.map((ambiguo) => (
            <FilaAmbiguo
              key={ambiguo.indice}
              ambiguo={ambiguo}
              valor={elegidos[ambiguo.indice] ?? ""}
              deshabilitado={enCurso}
              alElegir={(valor) => setElegidos((antes) => ({ ...antes, [ambiguo.indice]: valor }))}
            />
          ))}
        </>
      )}
      {vista.repetidos.length > 0 && (
        // Un nombre que aparece dos veces no se descarta en silencio: el entrenador decide si es otro chico
        <div>
          <h2 className="font-semibold">Repetidos en el archivo ({vista.repetidos.length})</h2>
          <p className="text-muted-foreground">Si no marcás nada, cada nombre se carga una sola vez.</p>
          {vista.repetidos.map(({ indice, nombre, apellido }) => (
            <Casilla
              key={indice}
              disabled={enCurso}
              checked={otros.includes(indice)}
              onChange={(e) =>
                setOtros((antes) => (e.target.checked ? [...antes, indice] : antes.filter((i) => i !== indice)))
              }
            >
              {nombre} {apellido} (fila {indice + 1}) es otro jugador con el mismo nombre
            </Casilla>
          ))}
        </div>
      )}
      <div className="flex flex-wrap items-center gap-4">
        <Button disabled={faltan > 0 || enCurso || props.actualizando} onClick={alConfirmar}>
          <Check aria-hidden />
          Confirmar importación
        </Button>
        {props.descartar}
        <p role="status" className="font-semibold">
          {estado}
        </p>
      </div>
      {fallo && <AvisoError {...fallo} />}
      <TablaDatos
        nombre="Jugadores del archivo"
        columnas={COLUMNAS}
        filas={filas(vista)}
        clave={(fila) => fila.indice}
        vacio={{ mensaje: "No hay otros jugadores en el archivo." }}
      />
      {vista.ausentes_en_archivo.length > 0 && (
        <details className="rounded-xl bg-card px-5 py-4">
          <summary className="cursor-pointer font-semibold">
            En la lista actual pero no en el archivo ({vista.ausentes_en_archivo.length}): no se quitan
          </summary>
          <ul className="pt-2 text-muted-foreground">
            {vista.ausentes_en_archivo.map((jugador) => (
              <li key={jugador.id}>{etiquetaJugador(jugador)}</li>
            ))}
          </ul>
        </details>
      )}
    </>
  );
}

interface FilaAmbiguoProps {
  ambiguo: Ambiguo;
  valor: string;
  deshabilitado: boolean;
  alElegir: (valor: string) => void;
}

function FilaAmbiguo({ ambiguo, valor, deshabilitado, alElegir }: FilaAmbiguoProps) {
  const idNombre = useId();
  const candidatos = ambiguo.candidatos.map(({ jugador, tiene_vinculo_vigente, ya_en_lista }) => ({
    valor: String(jugador.id),
    texto: [
      etiquetaJugador(jugador),
      tiene_vinculo_vigente ? "plantel actual" : "desvinculado",
      ...(ya_en_lista ? ["ya en lista"] : []),
    ].join(" · "),
  }));
  return (
    <div className="grid items-end gap-2 md:grid-cols-[1fr_2fr]">
      <p id={idNombre} className="md:pb-3">
        {ambiguo.nombre_original}
      </p>
      <Selector
        etiqueta="¿Quién es?"
        aria-describedby={idNombre}
        sinElegir="Elegí una opción"
        disabled={deshabilitado}
        value={valor}
        onChange={(e) => alElegir(e.target.value)}
        opciones={[
          ...candidatos,
          { valor: OTRO, texto: `Es otro jugador (dar de alta a ${ambiguo.nombre} ${ambiguo.apellido})` },
        ]}
      />
    </div>
  );
}

interface Fila {
  indice: number;
  nombre: string;
  icono: LucideIcon;
  texto: string;
  /** Si algo va a cambiar: se resalta. Lo que queda igual va en gris. */
  cambia: boolean;
}

/** Los nuevos y los existentes juntos, en el orden del archivo. */
function filas(vista: VistaPrevia): Fila[] {
  const nuevos = vista.nuevos.map(({ indice, nombre, apellido }) => ({
    indice,
    nombre: `${nombre} ${apellido}`,
    icono: UserPlus,
    texto: "Nuevo: se da de alta y se agrega",
    cambia: true,
  }));
  const existentes = vista.existentes.map(({ indice, jugador, ya_en_lista, requiere_revincular }) => {
    const base = { indice, nombre: etiquetaJugador(jugador), cambia: true };
    if (requiere_revincular) {
      const destino = ya_en_lista ? "ya está en la lista" : "se agrega a la lista";
      return { ...base, icono: Link2, texto: `Existente: se vuelve a vincular al club y ${destino}` };
    }
    if (ya_en_lista) return { ...base, icono: Check, texto: "Ya está en la lista", cambia: false };
    return { ...base, icono: ListPlus, texto: "Existente: se agrega a la lista" };
  });
  return [...nuevos, ...existentes].sort((a, b) => a.indice - b.indice);
}

const COLUMNAS: Columna<Fila>[] = [
  { titulo: "Jugador", celda: (fila) => fila.nombre },
  {
    titulo: "Qué va a pasar",
    celda: ({ icono: Icono, texto, cambia }) => (
      <span className={`flex items-center gap-2 ${cambia ? "font-medium" : "text-muted-foreground"}`}>
        <Icono aria-hidden className="size-4 shrink-0" />
        {texto}
      </span>
    ),
  },
];
