"use client";

import { Trash2 } from "lucide-react";

import { AvisoError } from "@/components/aviso-error";
import { Campo } from "@/components/campo";
import { Confirmacion, Dialogo } from "@/components/dialogo";
import { Formulario, type Valores } from "@/components/formulario";
import { Pagina } from "@/components/pagina";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Tarjeta } from "@/components/tarjeta";
import { CasillasCategorias, leerCategorias } from "@/components/torneos/casillas-categorias";
import { useFiltros } from "@/components/torneos/filtros";
import { PestanasTorneos } from "@/components/torneos/pestanas";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { errorDeDato } from "@/lib/api/errores";
import {
  type Categoria,
  type Competencia,
  type CompetenciaNueva,
  useAccionesCompetencias,
  useCategorias,
  useCompetencias,
} from "@/lib/api/torneos";

/** Las competencias del club y las categorias que juega cada una (US-107, US-113). */
export default function Competencias() {
  const { crear } = useAccionesCompetencias();
  const { data: categorias } = useCategorias();
  return (
    <Pagina titulo="Competencias">
      <PestanasTorneos />
      <div className="grid items-start gap-5 lg:grid-cols-[1fr_24rem]">
        <Listado />
        <Tarjeta titulo="Nueva competencia">
          <Formulario
            boton="Crear competencia"
            siFalla="No se pudo crear la competencia"
            alEnviar={async (valores) => crear(leerCompetencia(valores))}
          >
            <Campo etiqueta="Nombre de la competencia" name="nombre" autoComplete="off" />
            <Campo etiqueta="Año" name="anio" inputMode="numeric" autoComplete="off" />
            <Campo etiqueta="Tipo (opcional)" name="tipo" autoComplete="off" />
            {/* Mientras carga no se muestra: diria que no hay ninguna */}
            {categorias && <CasillasCategorias categorias={categorias} />}
          </Formulario>
        </Tarjeta>
      </div>
    </Pagina>
  );
}

/** Pasa lo escrito a lo que espera la API. El rango del año lo revisa ella; aca, solo que sea un numero. */
function leerCompetencia(valores: Valores): CompetenciaNueva {
  const { nombre = "", anio = "", tipo = "" } = valores;
  if (!/^\d+$/.test(anio.trim())) throw errorDeDato("El año debe ser un número entero.");
  return {
    nombre: nombre.trim(),
    anio: Number(anio),
    tipo: tipo.trim() || null,
    idCategorias: leerCategorias(valores),
  };
}

function Listado() {
  const competencias = useCompetencias();
  const categorias = useCategorias();
  const { visibles, filtros } = useFiltros(competencias.data ?? [], categorias.data ?? [], (competencia) => ({
    anio: competencia.anio,
    idCategorias: competencia.categorias.map((categoria) => categoria.idCategoria),
  }));

  const error = competencias.error ?? categorias.error;
  if (error) {
    return (
      <AvisoError
        titulo="No se pudieron cargar las competencias"
        error={error}
        alReintentar={() => {
          void competencias.mutate();
          void categorias.mutate();
        }}
      />
    );
  }
  if (!competencias.data || !categorias.data) return <Skeleton className="h-64" />;

  const catalogo = categorias.data; // dentro de las celdas TypeScript ya no sabe que llego
  const columnas: Columna<Competencia>[] = [
    { titulo: "Nombre", celda: (competencia) => <span className="font-bold">{competencia.nombre}</span> },
    { titulo: "Año", celda: (competencia) => competencia.anio, numerica: true },
    { titulo: "Tipo", celda: (competencia) => competencia.tipo || "—" },
    {
      titulo: "Categorías",
      celda: (competencia) => competencia.categorias.map((c) => c.nombre).join(", ") || "Sin categorías",
    },
    {
      titulo: "Acciones",
      celda: (competencia) => (
        <div className="flex justify-end gap-1">
          <ElegirCategorias competencia={competencia} categorias={catalogo} />
          <Eliminar competencia={competencia} />
        </div>
      ),
      numerica: true,
    },
  ];

  return (
    <div className="space-y-4">
      {filtros}
      <TablaDatos
        nombre="Competencias"
        columnas={columnas}
        filas={visibles}
        clave={(competencia) => competencia.idCompetencia}
        vacio={{
          mensaje:
            competencias.data.length === 0
              ? "Todavía no hay competencias. Creá la primera en «Nueva competencia»."
              : "Ninguna competencia coincide con los filtros. Elegí «Todos» o «Todas» para ver las demás.",
        }}
      />
    </div>
  );
}

function ElegirCategorias({ competencia, categorias }: { competencia: Competencia; categorias: Categoria[] }) {
  const { cambiarCategorias } = useAccionesCompetencias();
  return (
    <Dialogo
      titulo={`Categorías de ${competencia.nombre} (${competencia.anio})`}
      disparador={
        <Button variant="ghost" aria-label={`Categorías de ${competencia.nombre} (${competencia.anio})`}>
          Categorías
        </Button>
      }
    >
      {(cerrar) => (
        <Formulario
          boton="Guardar"
          siFalla="No se pudieron cambiar las categorías"
          alEnviar={async (valores) => {
            await cambiarCategorias(competencia.idCompetencia, leerCategorias(valores));
            cerrar();
          }}
          secundarios={
            <Button variant="ghost" onClick={cerrar}>
              Cancelar
            </Button>
          }
        >
          <CasillasCategorias categorias={categorias} tildadas={competencia.categorias.map((c) => c.idCategoria)} />
        </Formulario>
      )}
    </Dialogo>
  );
}

function Eliminar({ competencia }: { competencia: Competencia }) {
  const { eliminar } = useAccionesCompetencias();
  return (
    <Confirmacion
      titulo={`¿Eliminar ${competencia.nombre} (${competencia.anio})?`}
      descripcion="Se borra la competencia. Si tiene inscripciones o partidos, no se elimina."
      boton="Eliminar"
      siFalla="No se pudo eliminar la competencia"
      alConfirmar={() => eliminar(competencia.idCompetencia)}
      disparador={
        <Button
          variant="ghost"
          size="icon"
          className="text-destructive"
          aria-label={`Eliminar ${competencia.nombre} (${competencia.anio})`}
          title="Eliminar"
        >
          <Trash2 aria-hidden />
        </Button>
      }
    />
  );
}
