"use client";

import { useState } from "react";

import { Selector } from "@/components/selector";
import type { Categoria } from "@/lib/api/torneos";

interface Fila {
  anio?: number;
  idCategorias: number[];
}

/**
 * Filtrar por año y categoria. Devuelve los dos desplegables y lo que queda visible.
 *
 * `leer` dice el año y las categorias de cada elemento: una competencia puede tener varias y una inscripcion, una. Los
 * años que se ofrecen salen de los propios elementos.
 */
export function useFiltros<T>(elementos: readonly T[], categorias: readonly Categoria[], leer: (elemento: T) => Fila) {
  const [anioElegido, setAnio] = useState("");
  const [categoriaElegida, setCategoria] = useState("");

  const anios = [...new Set(elementos.flatMap((elemento) => leer(elemento).anio ?? []))].sort((a, b) => b - a);
  // Si lo elegido ya no esta (se borro la unica de ese año), no filtra: si no, la tabla queda vacia sin motivo a la vista
  const anio = anios.some((a) => String(a) === anioElegido) ? anioElegido : "";
  const categoria = categorias.some((c) => String(c.idCategoria) === categoriaElegida) ? categoriaElegida : "";

  const visibles = elementos.filter((elemento) => {
    const fila = leer(elemento);
    return (
      (!anio || String(fila.anio) === anio) && (!categoria || fila.idCategorias.map(String).includes(categoria))
    );
  });

  const filtros = (
    <div className="flex flex-wrap gap-4">
      <Selector
        etiqueta="Filtrar por año"
        className="w-44"
        sinElegir="Todos"
        opciones={anios.map((a) => ({ valor: a, texto: String(a) }))}
        value={anio}
        onChange={(evento) => setAnio(evento.target.value)}
      />
      <Selector
        etiqueta="Filtrar por categoría"
        className="w-56"
        sinElegir="Todas"
        opciones={categorias.map((c) => ({ valor: c.idCategoria, texto: c.nombre }))}
        value={categoria}
        onChange={(evento) => setCategoria(evento.target.value)}
      />
    </div>
  );
  return { visibles, filtros };
}
