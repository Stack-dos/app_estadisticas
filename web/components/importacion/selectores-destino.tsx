import { Campo } from "@/components/campo";
import type { DestinoTanda } from "@/components/importacion/tanda";
import { Selector } from "@/components/selector";
import type { Categoria, Competencia } from "@/lib/api/torneos";

interface Props {
  destino: DestinoTanda;
  competencias: readonly Competencia[];
  categorias: readonly Categoria[];
  deshabilitado: boolean;
  cambiar: (cambio: Partial<DestinoTanda>) => void;
}

/** La fecha, la competencia y la categoria. Son las mismas en la tanda y en la revision: se cambian en los dos lados. */
export function SelectoresDestino({ destino, competencias, categorias, deshabilitado, cambiar }: Props) {
  return (
    <div className="grid gap-4 md:grid-cols-3">
      <Campo
        etiqueta="Fecha del partido"
        name="fecha"
        type="date"
        title="La planilla no la trae: si no la sabés, poné una de esa temporada"
        disabled={deshabilitado}
        value={destino.fecha}
        onChange={(evento) => cambiar({ fecha: evento.target.value })}
      />
      <Selector
        etiqueta="Competencia"
        disabled={deshabilitado}
        value={destino.idCompetencia}
        onChange={(evento) => cambiar({ idCompetencia: Number(evento.target.value) })}
        opciones={competencias.map((c) => ({ valor: c.idCompetencia, texto: `${c.nombre} (${c.anio})` }))}
      />
      <Selector
        etiqueta="Categoría"
        disabled={deshabilitado}
        value={destino.idCategoria}
        onChange={(evento) => cambiar({ idCategoria: Number(evento.target.value) })}
        opciones={categorias.map((c) => ({ valor: c.idCategoria, texto: c.nombre }))}
      />
    </div>
  );
}
