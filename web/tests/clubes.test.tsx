import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";

import Clubes from "@/app/(interna)/clubes/page";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const router = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => router }));
beforeEach(() => router.push.mockClear());

const ATENAS = { idClub: 7, nombre: "Atenas" };
const UNION = { idClub: 8, nombre: "Unión" };
const RIVAL = { idClub: 9, nombre: "Rival Mal Escrito" };
const BASE = {
  "GET /api/sesion": { cuerpo: SESION },
  "GET /api/clubes/propios": { cuerpo: [ATENAS, UNION] },
  "GET /api/clubes/rivales": { cuerpo: [RIVAL] },
  "GET /api/clubes/7/jugadores": { cuerpo: [{ id: 1 }, { id: 2 }] },
  "GET /api/clubes/7/inscripciones": { cuerpo: [{ idCategoria: 1 }, { idCategoria: 1 }] },
  "GET /api/clubes/8/jugadores": { cuerpo: [] },
  "GET /api/clubes/8/inscripciones": { cuerpo: [] },
  "GET /api/clubes/9/jugadores": { cuerpo: [{ id: 3 }] },
  "GET /api/clubes/9/inscripciones": { cuerpo: [] },
};

function mostrar(extra: Parameters<typeof simularApi>[0] = {}) {
  const pedidos = simularApi({ ...BASE, ...extra });
  render(<Clubes />, { wrapper: DatosNuevos });
  return pedidos;
}
const fila = async (nombre: string) => within((await screen.findByText(nombre)).closest("li")!);

it("muestra cual esta en uso y el resumen de cada uno", async () => {
  mostrar();
  const atenas = await fila("Atenas");
  expect(atenas.getByText("En uso")).toBeInTheDocument();
  // Dos inscripciones en la misma categoria son una sola categoria
  expect(await atenas.findByText("1 categoría, 2 jugadores")).toBeInTheDocument();
  const union = await fila("Unión");
  expect(await union.findByText("0 categorías, 0 jugadores")).toBeInTheDocument();
  expect(screen.queryByText(/primero creá un club/)).not.toBeInTheDocument();
});

it("usar otro club lo deja activo y va a Inicio", async () => {
  const pedidos = mostrar({ "PUT /api/sesion/club": { cuerpo: { ...SESION, club_activo: UNION } } });
  await userEvent.click((await fila("Unión")).getByRole("button", { name: "Usar este club" }));
  await waitFor(() => expect(router.push).toHaveBeenCalledWith("/inicio"));
  expect(await pedidos.find((p) => p.method === "PUT")!.json()).toEqual({ idClub: 8 });
});

it("sin club activo explica para que hace falta", async () => {
  mostrar({ "GET /api/sesion": { cuerpo: { ...SESION, club_activo: null } } });
  expect(await screen.findByText(/primero creá un club o elegí uno/)).toBeInTheDocument();
});

it("crea un club, vacia el campo y vuelve a pedir la lista", async () => {
  const pedidos = mostrar({ "POST /api/clubes": { estado: 201, cuerpo: { idClub: 10, nombre: "Ferro" } } });
  await screen.findByText("Atenas");
  await userEvent.type(screen.getByLabelText("Nombre del club"), "Ferro{Enter}");
  await waitFor(() => expect(screen.getByLabelText("Nombre del club")).toHaveValue(""));
  expect(await pedidos.find((p) => p.method === "POST")!.json()).toEqual({ nombre: "Ferro" });
  expect(pedidos.filter((p) => p.url.endsWith("/clubes/propios"))).toHaveLength(2);
});

it("si el club ya existe lo dice y no borra lo escrito", async () => {
  mostrar({
    "POST /api/clubes": { estado: 409, cuerpo: { codigo: "ClubYaExisteError", mensaje: "Ya existe un club llamado 'Atenas'" } },
  });
  await userEvent.type(screen.getByLabelText("Nombre del club"), "Atenas{Enter}");
  expect(await screen.findByRole("alert")).toHaveTextContent("Ya existe un club llamado 'Atenas'");
  expect(screen.getByLabelText("Nombre del club")).toHaveValue("Atenas");
});

/** Abre la lista de rivales, que arranca cerrada. */
async function abrirRivales() {
  await userEvent.click(await screen.findByText("Clubes rivales (1)"));
  return fila("Rival Mal Escrito");
}

it("renombra un rival", async () => {
  const pedidos = mostrar({ "PUT /api/clubes/9": { cuerpo: { ...RIVAL, nombre: "Rival" } } });
  await userEvent.click((await abrirRivales()).getByRole("button", { name: "Renombrar Rival Mal Escrito" }));
  const campo = within(screen.getByRole("dialog")).getByLabelText("Nombre del club");
  expect(campo).toHaveValue("Rival Mal Escrito");
  await userEvent.clear(campo);
  await userEvent.type(campo, "Rival{Enter}");
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  expect(await pedidos.find((p) => p.method === "PUT")!.json()).toEqual({ nombre: "Rival" });
});

it("cancelar no elimina nada", async () => {
  const pedidos = mostrar();
  await userEvent.click((await abrirRivales()).getByRole("button", { name: "Eliminar Rival Mal Escrito" }));
  await userEvent.click(screen.getByRole("button", { name: "Cancelar" }));
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(pedidos.every((p) => p.method === "GET")).toBe(true);
});

it("si el rival tiene partidos no se elimina y dice por que", async () => {
  mostrar({
    "DELETE /api/clubes/9": { estado: 409, cuerpo: { codigo: "ClubEnUsoError", mensaje: "El club tiene partidos." } },
  });
  await userEvent.click((await abrirRivales()).getByRole("button", { name: "Eliminar Rival Mal Escrito" }));
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Eliminar" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("El club tiene partidos.");
  expect(screen.getByRole("dialog")).toBeInTheDocument();
});
