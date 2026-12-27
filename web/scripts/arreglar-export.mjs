// Corre despues de `next build`. En Windows, Next 16.5.3 guarda en carpetas lo que el navegador pide con puntos:
//
//   guarda  clubes/__next.!KGlu/clubes/__PAGE__.txt
//   pide    clubes/__next.!KGlu.clubes.__PAGE__.txt
//
// Sin ese archivo la app anda igual, pero cada clic recarga la pagina entera. El instalador se compila en Windows, asi
// que hay que corregirlo. En Linux los nombres ya salen bien y no hace nada. Lo vigila `e2e/acceso.spec.ts`: cuando
// Next lo arregle, este archivo se borra.
import { readdirSync, renameSync, rmSync } from "node:fs";
import { dirname, join, relative, sep } from "node:path";

const carpetas = readdirSync("out", { recursive: true, withFileTypes: true })
  .filter((entrada) => entrada.isDirectory() && entrada.name.startsWith("__next."))
  .map((entrada) => join(entrada.parentPath, entrada.name));

for (const carpeta of carpetas) {
  const destino = dirname(carpeta);
  for (const archivo of readdirSync(carpeta, { recursive: true, withFileTypes: true })) {
    if (!archivo.isFile()) continue;
    const ruta = join(archivo.parentPath, archivo.name);
    renameSync(ruta, join(destino, relative(destino, ruta).split(sep).join(".")));
  }
  rmSync(carpeta, { recursive: true });
}
