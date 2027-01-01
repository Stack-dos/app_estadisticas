import Link from "next/link";

interface Props {
  id: number;
  nombre: string;
}

/** El nombre de un jugador, que lleva a su ficha. */
export function NombreJugador({ id, nombre }: Props) {
  return (
    <Link
      href={`/jugadores/ver?id=${id}`}
      className="rounded-sm font-bold underline-offset-4 outline-none hover:underline focus-visible:ring-3 focus-visible:ring-ring"
    >
      {nombre}
    </Link>
  );
}
