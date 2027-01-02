import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";

import Competencias from "@/app/(interna)/competencias/page";

import { DatosNuevos, simularApi } from "./api-falsa";

vi.mock("next/navigation", () => ({ usePathname: () => "/competencias/" }));

const U13 = { idCategoria: 1, nombre: "U13" };
const U15 = { idCategoria: 2, nombre: "U15" };
const APERTURA = { idCompetencia: 3, nombre: "Apertura", anio: 2026, tipo: "Liga" };
const COPA = { idCompetencia: 4, nombre: "Copa", anio: 2025, tipo: null };

function mostrar(extra: Parameters<typeof simularApi>[0] = {}) {
  const pedidos = simularApi({
    "GET /api/categorias": { cuerpo: [U13, U15] },
    "GET /api/competencias": { cuerpo: [APERTURA, COPA] },
    "GET /api/competencias/3/categorias": { cuerpo: [U13] },
    "GET /api/competencias/4/categorias": { cuerpo: [] },
    ...extra,
  });
  render(<Competencias />, { wrapper: DatosNuevos });
  return pedidos;
}

const tabla = () => within(screen.getByRole("table", { name: "Competencias" }));

async function completar(anio: string) {
  await screen.findByRole("table");
  await userEvent.type(screen.getByLabelText("Nombre de la competencia"), "Clausura");
  await userEvent.type(screen.getByLabelText("Año"), anio);
  await userEvent.click(screen.getByRole("checkbox", { name: "U15" }));
  await userEvent.click(screen.getByRole("button", { name: "Crear competencia" }));
}

it("muestra cada competencia con su tipo y sus categorias", async () => {
  mostrar();
  await screen.findByRole("table");
  expect(tabla().getByRole("row", { name: /Apertura 2026 Liga U13/ })).toBeInTheDocument();
  expect(tabla().getByRole("row", { name: /Copa 2025 — Sin categorías/ })).toBeInTheDocument();
});

it("crea una competencia y vacia los campos", async () => {
  const pedidos = mostrar({ "POST /api/competencias": { estado: 201, cuerpo: APERTURA } });
  await completar("2027");
  await waitFor(() => expect(screen.getByLabelText("Nombre de la competencia")).toHaveValue(""));
  expect(screen.getByRole("checkbox", { name: "U15" })).not.toBeChecked();
  expect(await pedidos.find((p) => p.method === "POST")!.json()).toEqual({
    nombre: "Clausura",
    anio: 2027,
    tipo: null,
    idCategorias: [2],
  });
});

it("con un año que no es un numero no llama a la API", async () => {
  const pedidos = mostrar();
  await completar("dos mil");
  expect(await screen.findByRole("alert")).toHaveTextContent("El año debe ser un número entero.");
  expect(pedidos.some((p) => p.method === "POST")).toBe(false);
});

it("el dialogo arranca con lo habilitado y manda el conjunto final en un solo pedido", async () => {
  const pedidos = mostrar({ "PUT /api/competencias/3/categorias": { cuerpo: [U15] } });
  await userEvent.click(await screen.findByRole("button", { name: "Categorías de Apertura (2026)" }));
  const dialogo = within(screen.getByRole("dialog"));
  expect(dialogo.getByRole("checkbox", { name: "U13" })).toBeChecked();
  expect(dialogo.getByRole("checkbox", { name: "U15" })).not.toBeChecked();
  await userEvent.click(dialogo.getByRole("checkbox", { name: "U13" }));
  await userEvent.click(dialogo.getByRole("checkbox", { name: "U15" }));
  await userEvent.click(dialogo.getByRole("button", { name: "Guardar" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  const escrituras = pedidos.filter((p) => p.method !== "GET");
  expect(escrituras).toHaveLength(1);
  expect(await escrituras[0].json()).toEqual({ idCategorias: [2] });
});

it("si no se pueden cambiar, el dialogo queda abierto con el motivo", async () => {
  mostrar({
    "PUT /api/competencias/3/categorias": {
      estado: 409,
      cuerpo: { codigo: "CategoriaEnUsoError", mensaje: "U13 tiene inscriptos." },
    },
  });
  await userEvent.click(await screen.findByRole("button", { name: "Categorías de Apertura (2026)" }));
  const dialogo = within(screen.getByRole("dialog"));
  await userEvent.click(dialogo.getByRole("checkbox", { name: "U13" }));
  await userEvent.click(dialogo.getByRole("button", { name: "Guardar" }));
  expect(await dialogo.findByRole("alert")).toHaveTextContent("U13 tiene inscriptos.");
  expect(dialogo.getByRole("checkbox", { name: "U13" })).not.toBeChecked();
});

it("filtra por año y por categoria, y avisa si no queda ninguna", async () => {
  mostrar();
  await screen.findByRole("table");
  await userEvent.selectOptions(screen.getByLabelText("Filtrar por año"), "2025");
  expect(tabla().getByText("Copa")).toBeInTheDocument();
  expect(tabla().queryByText("Apertura")).not.toBeInTheDocument();
  await userEvent.selectOptions(screen.getByLabelText("Filtrar por categoría"), "U13");
  expect(screen.getByText(/Ninguna competencia coincide con los filtros/)).toBeInTheDocument();
});

it("sin competencias ni categorias dice que hacer", async () => {
  mostrar({ "GET /api/competencias": { cuerpo: [] }, "GET /api/categorias": { cuerpo: [] } });
  expect(await screen.findByText(/Creá la primera/)).toBeInTheDocument();
  expect(screen.getByText(/Todavía no hay categorías/)).toBeInTheDocument();
});

it("elimina despues de confirmar", async () => {
  const pedidos = mostrar({ "DELETE /api/competencias/3": { estado: 204 } });
  await userEvent.click(await screen.findByRole("button", { name: "Eliminar Apertura (2026)" }));
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Eliminar" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  expect(pedidos.some((p) => p.method === "DELETE")).toBe(true);
});
