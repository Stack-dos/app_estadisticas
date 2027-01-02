import Link from "next/link";
import { useId } from "react";

import { Campo } from "@/components/campo";
import { Opciones } from "@/components/opciones";
import type { Borrador } from "@/components/partidos/carga";
import { Selector } from "@/components/selector";
import type { Club } from "@/lib/api/clubes";
import type { Categoria, Competencia, Inscripcion } from "@/lib/api/torneos";

interface Props {
  borrador: Borrador;
  catalogo: {
    inscripciones: readonly Inscripcion[];
    competencias: readonly Competencia[];
    categorias: readonly Categoria[];
    rivales: readonly Club[];
  };
  cambiar: (cambio: Partial<Borrador>) => void;
  /** El torneo elegido no tiene jugadores habilitados: sin ellos no hay planilla. */
  listaVacia: boolean;
}

const CONDICIONES = [
  { valor: "local", texto: "Local" },
  { valor: "visitante", texto: "Visitante" },
] as const;

/** Paso 1: que partido es. */
export function PasoDatos({ borrador, catalogo, cambiar, listaVacia }: Props) {
  const idRivales = useId();
  const texto = ({ idCompetencia, idCategoria }: Inscripcion) => {
    const competencia = catalogo.competencias.find((c) => c.idCompetencia === idCompetencia);
    const categoria = catalogo.categorias.find((c) => c.idCategoria === idCategoria);
    return `${competencia?.nombre} (${competencia?.anio}) — ${categoria?.nombre}`;
  };
  return (
    <section className="space-y-5 rounded-xl bg-card p-6">
      <h2 className="text-xl font-extrabold">Datos del partido</h2>
      <div className="grid gap-5 md:grid-cols-2">
        <Selector
          etiqueta="Competencia y categoría"
          sinElegir="Elegí una"
          value={borrador.idInscripcion ?? ""}
          onChange={(evento) => cambiar({ idInscripcion: Number(evento.target.value) || null })}
          opciones={catalogo.inscripciones.map((i) => ({ valor: i.idInscripcion, texto: texto(i) }))}
        />
        <div>
          <Campo
            etiqueta="Rival"
            name="rival"
            list={idRivales}
            autoComplete="off"
            placeholder="Elegilo o escribí uno nuevo"
            value={borrador.rival}
            onChange={(evento) => cambiar({ rival: evento.target.value })}
          />
          {/* Las sugerencias del campo: es del navegador, y deja escribir uno que no esta */}
          <datalist id={idRivales}>
            {catalogo.rivales.map((club) => (
              <option key={club.idClub} value={club.nombre} />
            ))}
          </datalist>
        </div>
        <Campo
          etiqueta="Fecha"
          name="fecha"
          type="date"
          value={borrador.fecha}
          onChange={(evento) => cambiar({ fecha: evento.target.value })}
        />
        <Campo
          etiqueta="Estadio (opcional)"
          name="estadio"
          value={borrador.estadio}
          onChange={(evento) => cambiar({ estadio: evento.target.value })}
        />
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <span className="font-semibold">Tu equipo jugó de</span>
        <div className="rounded-full border-2">
          <Opciones
            nombre="Tu equipo jugó de"
            opciones={CONDICIONES}
            elegida={borrador.deLocal ? "local" : "visitante"}
            alElegir={(valor) => cambiar({ deLocal: valor === "local" })}
          />
        </div>
      </div>
      {listaVacia && (
        <p className="rounded-xl bg-aviso px-5 py-4 font-medium text-aviso-foreground">
          Tu lista de buena fe de este torneo está vacía: cargá tus jugadores primero.{" "}
          <Link href="/listas" className="font-bold underline">
            Ir a listas de buena fe
          </Link>
        </p>
      )}
    </section>
  );
}
