import { useId } from "react";

import { Selector } from "@/components/selector";
import type { VistaPrevia } from "@/lib/api/torneos";

type Ambiguo = VistaPrevia["ambiguos"][number];
type Jugador = VistaPrevia["ausentes_en_archivo"][number];

const OTRO = "otro";

/** Lo elegido en cada desplegable, por el `indice` del ambiguo: un id de jugador o `OTRO`. */
export type Elegidos = Record<number, string>;

/** Lo elegido como lo pide la API: el id del jugador, o `null` si es otro y hay que crearlo. */
export function resolver(ambiguos: readonly Ambiguo[], elegidos: Elegidos): Record<number, number | null> {
  const resoluciones: Record<number, number | null> = {};
  for (const { indice } of ambiguos) {
    const valor = elegidos[indice];
    if (valor) resoluciones[indice] = valor === OTRO ? null : Number(valor);
  }
  return resoluciones;
}

export const etiquetaJugador = ({ nombre_completo, anioNacimiento }: Jugador) =>
  anioNacimiento === null ? nombre_completo : `${nombre_completo} (${anioNacimiento})`;

interface FilaAmbiguoProps {
  ambiguo: Ambiguo;
  valor: string;
  deshabilitado: boolean;
  alElegir: (valor: string) => void;
}

/** Un nombre del archivo que puede ser de mas de un jugador, y el desplegable para decir cual es. */
export function FilaAmbiguo({ ambiguo, valor, deshabilitado, alElegir }: FilaAmbiguoProps) {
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
