"use client";

import { Download } from "lucide-react";
import { useEffect, useState } from "react";

import { Button, buttonVariants } from "@/components/ui/button";
import { api, pedir } from "@/lib/api/cliente";
import type { components } from "@/lib/api/esquema";

type Version = components["schemas"]["VersionPublicadaDTO"];

/**
 * Avisa que salio una version nueva. Si no hay internet o algo falla, no dice nada: la app anda igual sin actualizar.
 *
 * No usa SWR como el resto: la API contesta una sola vez por dia, y SWR vuelve a pedir todo al iniciar sesion. La segunda
 * respuesta viene vacia y borraria el aviso.
 */
export function AvisoVersion() {
  const [version, setVersion] = useState<Version | null>(null);

  useEffect(() => {
    pedir(api.GET("/api/version/nueva")).then(
      (nueva) => nueva && setVersion(nueva),
      () => {},
    );
  }, []);

  if (!version) return null;
  const cerrar = () => setVersion(null);
  return (
    <section
      aria-label="Versión nueva"
      className="flex flex-wrap items-center gap-x-4 gap-y-2 bg-secondary px-8 py-3 text-secondary-foreground"
    >
      <p role="status" className="mr-auto font-semibold">
        Hay una versión nueva de StatsPro: {version.tag.replace(/^v/, "")}.
      </p>
      <Button
        variant="ghost"
        onClick={() => {
          cerrar();
          pedir(api.POST("/api/version/omitida", { body: { tag: version.tag } })).catch(() => {}); // avisa otra vez
        }}
      >
        Omitir esta versión
      </Button>
      <Button variant="ghost" onClick={cerrar}>
        Ahora no
      </Button>
      {/* _blank: la ventana de la app lo abre en el navegador de siempre */}
      <a href={version.url} target="_blank" rel="noreferrer" onClick={cerrar} className={buttonVariants()}>
        <Download aria-hidden />
        Descargar
      </a>
    </section>
  );
}
