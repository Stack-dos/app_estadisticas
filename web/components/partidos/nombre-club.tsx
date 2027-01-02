import { EscudoClub } from "@/components/escudo-club";
import { cn } from "@/lib/utils";

interface Props {
  nombre: string;
  /** Si es el club activo: va en naranja, para encontrarlo de un vistazo. */
  propio: boolean;
}

/** Un equipo en una tabla o un titulo: su escudo y su nombre. El lila va solo en el escudo: como letra no se lee en claro. */
export function NombreClub({ nombre, propio }: Props) {
  return (
    <span className={cn("flex items-center gap-2.5 font-bold", propio && "text-marca-texto")}>
      <EscudoClub nombre={nombre} rival={!propio} />
      {nombre}
    </span>
  );
}
