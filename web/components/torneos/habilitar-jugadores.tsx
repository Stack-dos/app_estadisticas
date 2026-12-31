"use client";

import Link from "next/link";
import { useState } from "react";

import { AvisoError } from "@/components/aviso-error";
import { Casilla } from "@/components/casilla";
import { Tarjeta } from "@/components/tarjeta";
import { Button } from "@/components/ui/button";
import { useAccion } from "@/lib/api/accion";
import type { Jugador } from "@/lib/api/jugadores";
import { useAccionesInscripciones } from "@/lib/api/torneos";

interface Resultado {
  agregados: number;
  rechazados: { idJugador: number; nombre: string; motivo: string }[];
}

interface Props {
  idClub: number;
  idInscripcion: number;
  /** Todo el plantel del club. De ahi salen las casillas. */
  plantel: Jugador[];
  /** Lo que ya esta en la lista. No se ofrece de nuevo. */
  lista: Jugador[];
}

const etiqueta = (jugador: Jugador) =>
  jugador.anioNacimiento ? `${jugador.nombre_completo} (${jugador.anioNacimiento})` : jugador.nombre_completo;

/** Marca jugadores del plantel y los suma a la lista. Los que no entran se muestran con el motivo. */
export function HabilitarJugadores({ idClub, idInscripcion, plantel, lista }: Props) {
  const { agregarJugadores } = useAccionesInscripciones(idClub);
  const { fallo, enCurso, ejecutar } = useAccion();
  const [marcados, setMarcados] = useState<ReadonlySet<number>>(new Set());
  const [resultado, setResultado] = useState<Resultado | null>(null);

  const enLista = new Set(lista.map((jugador) => jugador.id));
  const disponibles = plantel.filter((jugador) => !enLista.has(jugador.id));
  const todos = disponibles.every((jugador) => marcados.has(jugador.id));

  function alternar(id: number) {
    const nuevos = new Set(marcados);
    if (nuevos.has(id)) nuevos.delete(id);
    else nuevos.add(id);
    setMarcados(nuevos);
  }

  async function agregar() {
    const ids = [...marcados];
    setResultado(null);
    const ok = await ejecutar("No se pudieron agregar los jugadores", async () => {
      const { agregados, rechazados } = await agregarJugadores(idInscripcion, ids);
      setResultado({
        agregados: agregados.length,
        rechazados: rechazados.map(({ idJugador, motivo }) => ({
          idJugador,
          nombre: plantel.find((jugador) => jugador.id === idJugador)?.nombre_completo ?? `Jugador ${idJugador}`,
          motivo,
        })),
      });
    });
    if (ok) setMarcados(new Set()); // si fallo, quedan marcados para reintentar
  }

  return (
    <Tarjeta titulo="Habilitar jugadores">
      {fallo && <AvisoError {...fallo} />}
      {plantel.length === 0 ? (
        <p className="text-muted-foreground">
          El club no tiene jugadores.{" "}
          <Link href="/jugadores" className="font-semibold text-foreground underline">
            Cargalos en Jugadores.
          </Link>
        </p>
      ) : disponibles.length === 0 ? (
        <p className="text-muted-foreground">Todo el plantel del club ya está en esta lista.</p>
      ) : (
        <>
          {disponibles.length > 1 && (
            <Casilla
              checked={todos}
              onChange={() => setMarcados(todos ? new Set() : new Set(disponibles.map((jugador) => jugador.id)))}
            >
              Seleccionar todos
            </Casilla>
          )}
          <div className="max-h-96 overflow-y-auto">
            {disponibles.map((jugador) => (
              <Casilla key={jugador.id} checked={marcados.has(jugador.id)} onChange={() => alternar(jugador.id)}>
                {etiqueta(jugador)}
              </Casilla>
            ))}
          </div>
          <Button disabled={enCurso || marcados.size === 0} onClick={agregar}>
            Agregar seleccionados ({marcados.size})
          </Button>
        </>
      )}
      {resultado && (
        <div role="status" className="space-y-2">
          {resultado.agregados > 0 && (
            <p>
              {resultado.agregados === 1
                ? "Se agregó 1 jugador a la lista."
                : `Se agregaron ${resultado.agregados} jugadores a la lista.`}
            </p>
          )}
          {resultado.rechazados.map((rechazado) => (
            <p key={rechazado.idJugador} className="text-destructive">
              {rechazado.nombre}: {rechazado.motivo}
            </p>
          ))}
        </div>
      )}
    </Tarjeta>
  );
}
