import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";

import Categorias from "@/app/(interna)/categorias/page";

import { DatosNuevos, simularApi } from "./api-falsa";

vi.mock("next/navigation", () => ({ usePathname: () => "/categorias/" }));

const U13 = { idCategoria: 1, nombre: "U13" };

function mostrar(extra: Parameters<typeof simularApi>[0] = {}) {
  const pedidos = simularApi({ "GET /api/categorias": { cuerpo: [U13] }, ...extra });
  render(<Categorias />, { wrapper: DatosNuevos });
  return pedidos;
}

it("marca la pestaña en la que esta", () => {
  mostrar();
  const pestanas = within(screen.getByRole("navigation", { name: "Torneos" }));
  expect(pestanas.getByRole("link", { name: "Categorías" })).toHaveAttribute("aria-current", "page");
  expect(pestanas.getByRole("link", { name: "Competencias" })).not.toHaveAttribute("aria-current");
});

it("crea una categoria, vacia el campo y vuelve a pedir el catalogo", async () => {
  const pedidos = mostrar({ "POST /api/categorias": { estado: 201, cuerpo: { idCategoria: 2, nombre: "U15" } } });
  await screen.findByText("U13");
  await userEvent.type(screen.getByLabelText("Nombre de la categoría"), "U15{Enter}");
  await waitFor(() => expect(screen.getByLabelText("Nombre de la categoría")).toHaveValue(""));
  expect(await pedidos.find((p) => p.method === "POST")!.json()).toEqual({ nombre: "U15" });
  expect(pedidos.filter((p) => p.method === "GET")).toHaveLength(2);
});

it("si una competencia la usa no se elimina y dice por que", async () => {
  mostrar({
    "DELETE /api/categorias/1": { estado: 409, cuerpo: { codigo: "CategoriaEnUsoError", mensaje: "La usa el Apertura." } },
  });
  await userEvent.click(await screen.findByRole("button", { name: "Eliminar U13" }));
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Eliminar" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("La usa el Apertura.");
});

it("sin categorias dice que hacer", async () => {
  mostrar({ "GET /api/categorias": { cuerpo: [] } });
  expect(await screen.findByText(/Creá la primera/)).toBeInTheDocument();
});
