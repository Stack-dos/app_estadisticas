import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";

import { MarcoInterno } from "@/components/marco-interno";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const router = vi.hoisted(() => ({ replace: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => router, usePathname: () => "/inicio" }));

const ATENAS = { idClub: 7, nombre: "Atenas" };
const UNION = { idClub: 8, nombre: "Unión" };
const mostrar = () => render(<MarcoInterno>contenido</MarcoInterno>, { wrapper: DatosNuevos });

it("con un solo club el menu ya esta, y deja agregar otro", async () => {
  simularApi({ "GET /api/sesion": { cuerpo: SESION }, "GET /api/clubes/propios": { cuerpo: [ATENAS] } });
  mostrar();
  await userEvent.click(await screen.findByRole("button", { name: "Atenas" }));
  expect(screen.getByText("contenido")).toBeInTheDocument();
  expect(await screen.findByRole("menuitemradio", { name: "Atenas" })).toBeChecked();
  expect(screen.getByRole("menuitem", { name: "Agregar club" })).toHaveAttribute("href", "/clubes");
});

it("solo arriba de todo puede dejar ver el estadio de atras", async () => {
  simularApi({ "GET /api/sesion": { cuerpo: SESION }, "GET /api/clubes/propios": { cuerpo: [ATENAS] } });
  mostrar();
  const barra = await screen.findByRole("banner");
  expect(barra).toHaveAttribute("data-arriba");
  vi.stubGlobal("scrollY", 300);
  fireEvent.scroll(window);
  expect(barra).not.toHaveAttribute("data-arriba");
  vi.unstubAllGlobals();
});

it("con mas de un club permite cambiarlo", async () => {
  const pedidos = simularApi({
    "GET /api/sesion": { cuerpo: SESION },
    "GET /api/clubes/propios": { cuerpo: [ATENAS, UNION] },
    "PUT /api/sesion/club": { cuerpo: { ...SESION, club_activo: UNION } },
  });
  mostrar();

  await userEvent.click(await screen.findByRole("button", { name: "Atenas" }));
  expect(screen.getByRole("menuitemradio", { name: "Atenas" })).toBeChecked();
  await userEvent.click(screen.getByRole("menuitemradio", { name: "Unión" }));

  expect(await screen.findByRole("button", { name: "Unión" })).toBeInTheDocument();
  const cambio = pedidos.find((pedido) => pedido.method === "PUT");
  expect(await cambio?.json()).toEqual({ idClub: 8 });
  // Lo que se habia pedido para el otro club se vuelve a pedir
  await waitFor(() => expect(pedidos.filter((p) => p.url.endsWith("/clubes/propios"))).toHaveLength(2));
});

it("sin club activo lo dice", async () => {
  simularApi({
    "GET /api/sesion": { cuerpo: { ...SESION, club_activo: null } },
    "GET /api/clubes/propios": { cuerpo: [] },
  });
  mostrar();
  expect(await screen.findByText("Sin club elegido")).toBeInTheDocument();
});

it("si no se puede cambiar de club lo avisa y deja el que estaba", async () => {
  simularApi({
    "GET /api/sesion": { cuerpo: SESION },
    "GET /api/clubes/propios": { cuerpo: [ATENAS, UNION] },
    "PUT /api/sesion/club": { estado: 503, cuerpo: { codigo: "error_persistencia", mensaje: "No se pudo guardar." } },
  });
  mostrar();
  await userEvent.click(await screen.findByRole("button", { name: "Atenas" }));
  await userEvent.click(screen.getByRole("menuitemradio", { name: "Unión" }));

  expect(await screen.findByRole("alert")).toHaveTextContent("No se pudo guardar.");
  expect(screen.getByRole("button", { name: "Atenas" })).toBeInTheDocument();
});

it("al cerrar la sesion deja de mostrar la pantalla y vuelve al login", async () => {
  simularApi({
    "GET /api/sesion": { cuerpo: SESION },
    "GET /api/clubes/propios": { cuerpo: [ATENAS] },
    "DELETE /api/sesion": { estado: 204 },
  });
  mostrar();
  await userEvent.click(await screen.findByRole("button", { name: "Cerrar sesión" }));
  await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/login"));
  expect(screen.queryByText("contenido")).not.toBeInTheDocument();
});
