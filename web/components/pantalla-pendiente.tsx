import { Pagina } from "@/components/pagina";

/** Ocupa el lugar de una pantalla hasta que su historia la pase desde Flet. */
export function PantallaPendiente({ titulo, historia }: { titulo: string; historia: string }) {
  return (
    <Pagina titulo={titulo}>
      <p className="text-muted-foreground">
        Esta pantalla todavía no está en la interfaz nueva: llega con la {historia}. Mientras tanto, usala en la
        aplicación actual.
      </p>
    </Pagina>
  );
}
