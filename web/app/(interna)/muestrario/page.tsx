import { notFound } from "next/navigation";

import { EscudoClub } from "@/components/escudo-club";
import { Estadio } from "@/components/estadio";
import { Pagina } from "@/components/pagina";
import { TablaDatos, type Columna } from "@/components/tabla-datos";
import { Button } from "@/components/ui/button";

interface Lider {
  id: number;
  jugador: string;
  partidos: number;
  puntos: number;
  promedio: string;
}

const LIDERES: Lider[] = [
  { id: 1, jugador: "Jugadora Uno", partidos: 12, puntos: 214, promedio: "17,8" },
  { id: 2, jugador: "Jugadora Dos", partidos: 9, puntos: 98, promedio: "10,9" },
  { id: 3, jugador: "Jugadora Tres", partidos: 11, puntos: 87, promedio: "7,9" },
  { id: 4, jugador: "Jugadora Cuatro", partidos: 8, puntos: 5, promedio: "0,6" },
];

const COLUMNAS: Columna<Lider>[] = [
  { titulo: "Jugador", celda: (l) => l.jugador },
  { titulo: "PJ", celda: (l) => l.partidos, numerica: true },
  { titulo: "PTS", celda: (l) => l.puntos, numerica: true },
  { titulo: "Promedio", celda: (l) => l.promedio, numerica: true },
];

/** Los componentes compartidos, uno al lado del otro y con datos inventados. Solo existe con `make web`. */
export default function Muestrario() {
  if (process.env.NODE_ENV === "production") notFound();
  return (
    <Pagina titulo="Muestrario" subtitulo="Los componentes compartidos, con datos inventados">
      <TablaDatos nombre="Líderes" columnas={COLUMNAS} filas={LIDERES} clave={(l) => l.id} vacio={{ mensaje: "" }} />
      <TablaDatos
        nombre="Líderes"
        columnas={COLUMNAS}
        filas={[]}
        clave={(l) => l.id}
        vacio={{ mensaje: "Todavía no hay partidos cargados.", accion: <Button>Cargar partido</Button> }}
      />
      <div className="flex flex-wrap gap-2">
        <Button>Guardar</Button>
        <Button variant="secondary">Editar</Button>
        <Button variant="outline">Cancelar</Button>
        <Button variant="ghost">Volver</Button>
        <Button variant="destructive">Eliminar</Button>
        <Button disabled>Guardar</Button>
      </div>
      <p>
        <span className="rounded-full bg-exito px-3 py-1 text-sm font-bold text-exito-foreground">Victoria +13</span>
      </p>
      <Estadio className="flex h-72 items-center justify-center gap-6 rounded-xl">
        <EscudoClub nombre="Ceibo Básquet" className="h-14" />
        <p className="cifra text-9xl">
          <span className="text-marca-texto">61</span> <span className="text-rival">48</span>
        </p>
        <EscudoClub nombre="Molino Viejo" rival className="h-14" />
      </Estadio>
    </Pagina>
  );
}
