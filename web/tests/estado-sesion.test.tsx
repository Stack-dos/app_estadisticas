import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";

import { EstadoSesion } from "@/components/estado-sesion";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const router = vi.hoisted(() => ({ replace: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => router }));

beforeEach(() => router.replace.mockClear());

const mostrar = () => render(<EstadoSesion />, { wrapper: DatosNuevos });

it("con una sesion abierta pasa a Inicio", async () => {
  simularApi({ "GET /api/sesion": { cuerpo: SESION } });
  mostrar();
  expect(screen.getByRole("status", { name: "Conectando" })).toBeInTheDocument();
  await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/inicio"));
});

it("avisa si no hay nadie logueado", async () => {
  simularApi({ "GET /api/sesion": { cuerpo: { usuario: null, club_activo: null } } });
  mostrar();
  expect(await screen.findByText("Todavía no iniciaste sesión.")).toBeInTheDocument();
  expect(router.replace).not.toHaveBeenCalled();
});

it("sin la API muestra un error claro y permite reintentar", async () => {
  vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
  mostrar();
  expect(await screen.findByRole("alert")).toHaveTextContent("StatsPro no responde");

  simularApi({ "GET /api/sesion": { cuerpo: SESION } });
  await userEvent.click(screen.getByRole("button", { name: "Reintentar" }));
  await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/inicio"));
});
