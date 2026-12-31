import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";

import { EstadoSesion } from "@/components/estado-sesion";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const mostrar = () => render(<EstadoSesion />, { wrapper: DatosNuevos });

it("saluda al usuario y muestra su club", async () => {
  simularApi({ "GET /api/sesion": { cuerpo: SESION } });
  mostrar();
  expect(screen.getByRole("status", { name: "Conectando" })).toBeInTheDocument();
  expect(await screen.findByText("Hola, Ana · Atenas")).toBeInTheDocument();
});

it("avisa si no hay nadie logueado", async () => {
  simularApi({ "GET /api/sesion": { cuerpo: { usuario: null, club_activo: null } } });
  mostrar();
  expect(await screen.findByText("Todavía no iniciaste sesión.")).toBeInTheDocument();
});

it("sin la API muestra un error claro y permite reintentar", async () => {
  vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
  mostrar();
  expect(await screen.findByRole("alert")).toHaveTextContent("StatsPro no responde");

  simularApi({ "GET /api/sesion": { cuerpo: SESION } });
  await userEvent.click(screen.getByRole("button", { name: "Reintentar" }));
  expect(await screen.findByText("Hola, Ana · Atenas")).toBeInTheDocument();
});
