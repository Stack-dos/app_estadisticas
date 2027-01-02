import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";

import Listas from "@/app/(interna)/listas/page";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

vi.mock("next/navigation", () => ({ usePathname: () => "/listas/" }));

const ANA = { id: 1, nombre: "Ana", apellido: "Gómez", nombre_completo: "Ana Gómez", anioNacimiento: 2013 };
const BEA = { id: 2, nombre: "Bea", apellido: "Ruiz", nombre_completo: "Bea Ruiz", anioNacimiento: 2012 };
const EVA = { id: 3, nombre: "Eva", apellido: "Sosa", nombre_completo: "Eva Sosa", anioNacimiento: null };
const PLANTEL = [ANA, BEA, EVA];
const APERTURA = { idInscripcion: 1, idClub: 7, idCompetencia: 1, idCategoria: 1, idListaBuenaFe: 1 };
const LIGA = { idInscripcion: 2, idClub: 7, idCompetencia: 2, idCategoria: 2, idListaBuenaFe: 2 };

const BASE = {
  "GET /api/sesion": { cuerpo: SESION },
  "GET /api/competencias": {
    cuerpo: [
      { idCompetencia: 1, nombre: "Apertura", anio: 2026, tipo: null },
      { idCompetencia: 2, nombre: "Liga", anio: 2026, tipo: null },
    ],
  },
  "GET /api/competencias/1/categorias": { cuerpo: [] },
  "GET /api/competencias/2/categorias": { cuerpo: [] },
  "GET /api/categorias": {
    cuerpo: [
      { idCategoria: 1, nombre: "U13" },
      { idCategoria: 2, nombre: "U15" },
    ],
  },
  "GET /api/clubes/7/inscripciones": { cuerpo: [APERTURA, LIGA] },
  "GET /api/clubes/7/jugadores": { cuerpo: PLANTEL },
  "GET /api/inscripciones/1/jugadores": { cuerpo: [ANA] },
  "GET /api/inscripciones/2/jugadores": { cuerpo: [] },
};

async function mostrar(extra: Parameters<typeof simularApi>[0] = {}) {
  const pedidos = simularApi({ ...BASE, ...extra });
  render(<Listas />, { wrapper: DatosNuevos });
  await screen.findByRole("heading", { name: "Listas de buena fe" });
  return pedidos;
}

const rutas = (pedidos: Request[]) => pedidos.map((p) => `${p.method} ${new URL(p.url).pathname}`);

it("sin inscripciones lleva a Inscripciones", async () => {
  await mostrar({ "GET /api/clubes/7/inscripciones": { cuerpo: [] } });
  expect(await screen.findByRole("link", { name: "Ir a Inscripciones" })).toHaveAttribute("href", "/inscripciones");
});

it("muestra la primera inscripcion y al elegir otra pide su lista", async () => {
  const pedidos = await mostrar();
  expect(await screen.findByText("Ana Gómez")).toBeInTheDocument();
  await userEvent.selectOptions(screen.getByRole("combobox", { name: "Inscripción" }), "Liga (2026) — U15");
  expect(await screen.findByText(/no tiene jugadores/)).toBeInTheDocument();
  expect(rutas(pedidos)).toContain("GET /api/inscripciones/2/jugadores");
});

it("las casillas no ofrecen a los que ya estan en la lista", async () => {
  await mostrar();
  expect(await screen.findByRole("checkbox", { name: "Bea Ruiz (2012)" })).toBeInTheDocument();
  expect(screen.queryByRole("checkbox", { name: /Ana Gómez/ })).not.toBeInTheDocument();
});

it("seleccionar todos y agregar manda los ids y muestra agregados y rechazados", async () => {
  const pedidos = await mostrar({
    "POST /api/inscripciones/1/jugadores": {
      cuerpo: { agregados: [2], rechazados: [{ idJugador: 3, motivo: "Ya está en otra lista" }] },
    },
  });
  await userEvent.click(await screen.findByRole("checkbox", { name: "Seleccionar todos" }));
  await userEvent.click(screen.getByRole("button", { name: "Agregar seleccionados (2)" }));
  expect(await screen.findByRole("status")).toHaveTextContent("Se agregó 1 jugador a la lista.");
  expect(screen.getByText("Eva Sosa: Ya está en otra lista")).toHaveClass("text-destructive");
  const envio = pedidos.find((p) => p.method === "POST")!;
  expect(await envio.json()).toEqual({ idJugadores: [2, 3] });
});

it("quitar saca al jugador sin pedir confirmacion", async () => {
  const pedidos = await mostrar({ "DELETE /api/inscripciones/1/jugadores/1": { estado: 204 } });
  await userEvent.click(await screen.findByRole("button", { name: "Quitar a Ana Gómez" }));
  await waitFor(() => expect(rutas(pedidos)).toContain("DELETE /api/inscripciones/1/jugadores/1"));
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
});

it("vaciar lista pide confirmacion y recien ahi manda el DELETE", async () => {
  const pedidos = await mostrar({ "DELETE /api/inscripciones/1/jugadores": { estado: 204 } });
  await userEvent.click(await screen.findByRole("button", { name: "Vaciar lista" }));
  expect(rutas(pedidos)).not.toContain("DELETE /api/inscripciones/1/jugadores");
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Vaciar lista" }));
  await waitFor(() => expect(rutas(pedidos)).toContain("DELETE /api/inscripciones/1/jugadores"));
});

it("con todo el plantel en la lista lo dice", async () => {
  await mostrar({ "GET /api/inscripciones/1/jugadores": { cuerpo: PLANTEL } });
  expect(await screen.findByText("Todo el plantel del club ya está en esta lista.")).toBeInTheDocument();
});
