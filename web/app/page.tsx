import { Estadio } from "@/components/estadio";
import { EstadoSesion } from "@/components/estado-sesion";
import { Logo } from "@/components/logo";
import { LEMA_APP } from "@/lib/marca";

export default function Portada() {
  return (
    <Estadio className="flex min-h-dvh flex-col items-center justify-center p-6 text-center">
      <main className="flex animate-entrada flex-col items-center gap-4 rounded-3xl bg-background/75 px-10 py-8">
        <h1>
          <Logo className="text-4xl" />
        </h1>
        <p className="text-muted-foreground">{LEMA_APP}</p>
        <EstadoSesion />
      </main>
    </Estadio>
  );
}
