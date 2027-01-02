import { cn } from "@/lib/utils";

/** Dos letras para el escudo: "Hindú Club" es "HC" "Estrella del Sur", "ES" y "Atenas", "AT". */
export function iniciales(nombre: string): string {
  // Los conectores van en minuscula: "del" no cuenta, pero el "La" de "La Plata" si
  const [primera = "", segunda] = nombre.trim().split(/\s+(?:\p{Ll}\S*\s+)*/u);
  return (segunda ? primera[0] + segunda[0] : primera.slice(0, 2)).toUpperCase();
}

interface Props {
  nombre: string;
  /** Lila en vez de naranja: el color dice de que lado esta el club. */
  rival?: boolean;
  className?: string;
}

/** El escudo de un club. Es un adorno: el nombre va siempre escrito al lado. */
export function EscudoClub({ nombre, rival = false, className }: Props) {
  return (
    <svg viewBox="0 0 50 56" aria-hidden className={cn("h-8 shrink-0", className)}>
      <path d="M3 4h44v26c0 12-9 20-22 24C12 50 3 42 3 30z" className={rival ? "fill-rival" : "fill-marca"} />
      <text
        x="25"
        y="35"
        textAnchor="middle"
        fontSize="21"
        fontWeight="800"
        className={rival ? "fill-rival-foreground" : "fill-marca-foreground"}
      >
        {iniciales(nombre)}
      </text>
    </svg>
  );
}
