import Link from "next/link";

import { Casilla } from "@/components/casilla";
import type { Valores } from "@/components/formulario";
import type { Categoria } from "@/lib/api/torneos";

// Formulario junta los campos por name y los repetidos se pisan: cada casilla lleva el suyo, con el id adentro
const PREFIJO = "categoria-";

/** Una casilla por categoria del catalogo, para elegir las que juega una competencia. */
export function CasillasCategorias({
  categorias,
  tildadas = [],
}: {
  categorias: readonly Categoria[];
  tildadas?: readonly number[];
}) {
  return (
    <fieldset>
      <legend className="mb-2 font-semibold">Categorías que juega</legend>
      {categorias.length === 0 ? (
        <p className="text-muted-foreground">
          Todavía no hay categorías: creá alguna en{" "}
          <Link href="/categorias" className="underline">
            Categorías
          </Link>
          .
        </p>
      ) : (
        categorias.map(({ idCategoria, nombre }) => (
          <Casilla key={idCategoria} name={`${PREFIJO}${idCategoria}`} defaultChecked={tildadas.includes(idCategoria)}>
            {nombre}
          </Casilla>
        ))
      )}
    </fieldset>
  );
}

/** Los ids de las casillas tildadas: las otras no llegan en lo que junta el formulario. */
export function leerCategorias(valores: Valores): number[] {
  return Object.keys(valores)
    .filter((nombre) => nombre.startsWith(PREFIJO))
    .map((nombre) => Number(nombre.slice(PREFIJO.length)));
}
