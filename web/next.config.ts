import type { NextConfig } from "next";
import { PHASE_DEVELOPMENT_SERVER } from "next/constants";

const comun: NextConfig = {
  devIndicators: { position: "bottom-right" }, // a la izquierda tapa la "Guía" del menu
  turbopack: {
    rules: {
      "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" },
    },
  },
};

export default function configurar(fase: string): NextConfig {
  if (fase === PHASE_DEVELOPMENT_SERVER) {
    // En desarrollo el front y la API estan en puertos distintos. Next reenvia `/api` y para el navegador es uno solo,
    // como en la app instalada. La direccion la pone `make web`.
    const api = process.env.STATSPRO_API_URL;
    return { ...comun, rewrites: async () => (api ? [{ source: "/api/:ruta*", destination: `${api}/api/:ruta*` }] : []) };
  }
  return {
    ...comun,
    // `next build` deja HTML, CSS y JS sueltos en `out/`: en la PC del usuario no hay Node (ADR-014).
    output: "export",
    // `/clubes` sale como `clubes/index.html`, que cualquier servidor de archivos encuentra solo.
    trailingSlash: true,
  };
}
