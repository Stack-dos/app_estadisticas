import { readFile } from "node:fs/promises";

import Markdown, { type Components } from "react-markdown";

import { MarcoGuia } from "@/components/marco-guia";

/** El manual, el mismo archivo que muestra Flet. Se lee al compilar: queda escrito en el HTML. */
const GUIA = "../src/assets/guia.md";

const ESTILOS: Components = {
  h1: ({ children }) => <h1 className="cifra text-5xl text-balance sm:text-6xl">{children}</h1>,
  h2: ({ children }) => <h2 className="pt-6 text-2xl font-extrabold">{children}</h2>,
  hr: () => null, // los titulos ya separan
  ol: ({ children, start }) => (
    <ol start={start} className="list-decimal space-y-3 pl-6 marker:font-bold marker:text-marca-texto">
      {children}
    </ol>
  ),
  ul: ({ children }) => <ul className="list-disc space-y-2 pl-6 marker:text-muted-foreground">{children}</ul>,
  code: ({ children }) => <code className="rounded bg-muted px-1.5 py-0.5">{children}</code>,
};

export default async function Guia() {
  const texto = await readFile(GUIA, "utf8");
  return (
    <MarcoGuia>
      <main className="mx-auto max-w-3xl animate-entrada space-y-4 px-4 pt-4 pb-16 text-lg leading-relaxed sm:px-8">
        <Markdown components={ESTILOS}>{texto}</Markdown>
      </main>
    </MarcoGuia>
  );
}
