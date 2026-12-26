import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";

import { TablaDatos, type Columna } from "@/components/tabla-datos";

interface Fila {
  id: number;
  jugador: string;
  puntos: number;
}

const COLUMNAS: Columna<Fila>[] = [
  { titulo: "Jugador", celda: (fila) => fila.jugador },
  { titulo: "PTS", celda: (fila) => fila.puntos, numerica: true },
];
const VACIO = { mensaje: "Todavía no hay jugadores.", accion: <button>Agregar jugador</button> };

function mostrar(filas: Fila[]) {
  render(<TablaDatos nombre="Jugadores" columnas={COLUMNAS} filas={filas} clave={(f) => f.id} vacio={VACIO} />);
}

it("muestra una fila por dato, en orden", () => {
  mostrar([
    { id: 1, jugador: "Ana", puntos: 12 },
    { id: 2, jugador: "Eva", puntos: 0 },
  ]);
  const filas = within(screen.getByRole("table", { name: "Jugadores" })).getAllByRole("row");
  expect(filas.map((fila) => [...fila.children].map((celda) => celda.textContent))).toEqual([
    ["Jugador", "PTS"],
    ["Ana", "12"],
    ["Eva", "0"],
  ]);
});

it("alinea a la derecha los numeros y su titulo, y nada mas", () => {
  mostrar([{ id: 1, jugador: "Ana", puntos: 12 }]);
  expect(screen.getByRole("columnheader", { name: "PTS" })).toHaveClass("text-right");
  expect(screen.getByRole("cell", { name: "12" })).toHaveClass("text-right");
  expect(screen.getByRole("cell", { name: "Ana" })).not.toHaveClass("text-right");
});

it("vacia dice que hacer en vez de mostrar los titulos solos", () => {
  mostrar([]);
  expect(screen.queryByRole("table")).not.toBeInTheDocument();
  expect(screen.getByText("Todavía no hay jugadores.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Agregar jugador" })).toBeInTheDocument();
});
