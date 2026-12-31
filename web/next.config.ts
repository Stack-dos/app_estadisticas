import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // `next build` deja HTML, CSS y JS sueltos en `out/`: en la PC del usuario no hay Node (ADR-014).
  output: "export",
  // `/clubes` sale como `clubes/index.html`, que cualquier servidor de archivos encuentra solo.
  trailingSlash: true,
  turbopack: {
    rules: {
      "*.css": { loaders: ["@tailwindcss/turbopack"], as: "*.css" },
    },
  },
};

export default nextConfig;
