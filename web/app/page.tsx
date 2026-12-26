import { BotonTema } from "@/components/boton-tema";
import { EstadoSesion } from "@/components/estado-sesion";
import { LEMA_APP, NOMBRE_APP } from "@/lib/marca";

export default function Portada() {
  return (
    <main className="flex min-h-dvh flex-col items-center justify-center gap-4 p-6 text-center">
      {/* Un SVG no necesita el optimizador de next/image, que ademas no existe en una exportacion estatica */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/logo/statspro-isotipo.svg" alt="" width={120} height={120} />
      <h1 className="text-3xl font-semibold">{NOMBRE_APP}</h1>
      <p className="text-muted-foreground">{LEMA_APP}</p>
      <EstadoSesion />
      <BotonTema />
    </main>
  );
}
