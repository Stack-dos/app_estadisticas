"use client";

import { Trash2 } from "lucide-react";

import { AvisoError } from "@/components/aviso-error";
import { Campo } from "@/components/campo";
import { Confirmacion } from "@/components/dialogo";
import { Formulario } from "@/components/formulario";
import { Pagina } from "@/components/pagina";
import { type Columna, TablaDatos } from "@/components/tabla-datos";
import { Tarjeta } from "@/components/tarjeta";
import { PestanasTorneos } from "@/components/torneos/pestanas";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { type Categoria, useAccionesCategorias, useCategorias } from "@/lib/api/torneos";

/** El catalogo de categorias: U13, U15, Primera... (US-113). */
export default function Categorias() {
  const { crear } = useAccionesCategorias();
  return (
    <Pagina
      titulo="Categorías"
      subtitulo="Son comunes a todas las competencias. Las que juega cada una se eligen en Competencias."
    >
      <PestanasTorneos />
      <div className="grid items-start gap-5 lg:grid-cols-[1fr_24rem]">
        <Catalogo />
        <Tarjeta titulo="Nueva categoría">
          <Formulario
            boton="Crear categoría"
            siFalla="No se pudo crear la categoría"
            alEnviar={({ nombre = "" }) => crear(nombre)}
          >
            <Campo etiqueta="Nombre de la categoría" name="nombre" autoComplete="off" />
          </Formulario>
        </Tarjeta>
      </div>
    </Pagina>
  );
}

const COLUMNAS: Columna<Categoria>[] = [
  { titulo: "Nombre", celda: (categoria) => <span className="font-bold">{categoria.nombre}</span> },
  { titulo: "Acciones", celda: (categoria) => <Eliminar categoria={categoria} />, numerica: true },
];

function Catalogo() {
  const { data: categorias, error, mutate } = useCategorias();
  if (error) {
    return <AvisoError titulo="No se pudieron cargar las categorías" error={error} alReintentar={() => void mutate()} />;
  }
  if (!categorias) return <Skeleton className="h-64" />;
  return (
    <TablaDatos
      nombre="Categorías"
      columnas={COLUMNAS}
      filas={categorias}
      clave={(categoria) => categoria.idCategoria}
      vacio={{ mensaje: "Todavía no hay categorías. Creá la primera, por ejemplo «U13»." }}
    />
  );
}

function Eliminar({ categoria }: { categoria: Categoria }) {
  const { eliminar } = useAccionesCategorias();
  return (
    <Confirmacion
      titulo={`¿Eliminar ${categoria.nombre}?`}
      descripcion="Se borra del catálogo. Si alguna competencia la usa, no se elimina."
      boton="Eliminar"
      siFalla="No se pudo eliminar la categoría"
      alConfirmar={() => eliminar(categoria.idCategoria)}
      disparador={
        <Button
          variant="ghost"
          size="icon"
          className="text-destructive"
          aria-label={`Eliminar ${categoria.nombre}`}
          title="Eliminar"
        >
          <Trash2 aria-hidden />
        </Button>
      }
    />
  );
}
