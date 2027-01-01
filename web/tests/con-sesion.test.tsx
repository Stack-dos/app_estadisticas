import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";

import Portada from "@/app/page";
import { MarcoAcceso } from "@/components/marco-acceso";
import { MarcoInterno } from "@/components/marco-interno";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const router = vi.hoisted(() => ({ replace: vi.fn() }));
const ruta = vi.hoisted(() => ({ actual: "/inicio" }));
vi.mock("next/navigation", () => ({ useRouter: () => router, usePathname: () => ruta.actual }));

beforeEach(() => {
  router.replace.mockClear();
  ruta.actual = "/inicio";
});

const SIN_SESION = { usuario: null, club_activo: null };
const interna = <MarcoInterno>pantalla</MarcoInterno>;
const acceso = <MarcoAcceso>pantalla</MarcoAcceso>;

it.each([
  ["la portada", <Portada key="p" />, SESION, "/inicio"],
  ["la portada", <Portada key="p" />, SIN_SESION, "/login"],
  ["una pantalla interna", interna, SIN_SESION, "/login"],
  ["el login", acceso, SESION, "/inicio"],
])("%s lleva a otra pantalla segun la sesion", async (_, pantalla, sesion, destino) => {
  simularApi({ "GET /api/sesion": { cuerpo: sesion } });
  render(pantalla, { wrapper: DatosNuevos });
  expect(screen.getByRole("status", { name: "Conectando" })).toBeInTheDocument();
  await waitFor(() => expect(router.replace).toHaveBeenCalledWith(destino));
  expect(screen.queryByText("pantalla")).not.toBeInTheDocument();
});

it.each([
  ["interna, con sesion", interna, SESION],
  ["de acceso, sin sesion", acceso, SIN_SESION],
])("una pantalla %s se queda", async (_, pantalla, sesion) => {
  simularApi({ "GET /api/sesion": { cuerpo: sesion }, "GET /api/clubes/propios": { cuerpo: [] } });
  render(pantalla, { wrapper: DatosNuevos });
  expect(await screen.findByText("pantalla")).toBeInTheDocument();
  expect(router.replace).not.toHaveBeenCalled();
});

it.each([
  ["/jugadores/", true],
  ["/partidos/ver/", true],
  ["/jugadores/ver/", true],
  ["/categorias/", true],
  ["/inicio/", false],
  ["/clubes/", false],
  ["/partidos/importar/", false],
])("sin club activo, %s lleva a elegir uno: %s", async (actual, lleva) => {
  ruta.actual = actual;
  simularApi({
    "GET /api/sesion": { cuerpo: { ...SESION, club_activo: null } },
    "GET /api/clubes/propios": { cuerpo: [] },
  });
  render(interna, { wrapper: DatosNuevos });
  if (lleva) await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/clubes"));
  else expect(await screen.findByText("pantalla")).toBeInTheDocument();
});

it("sin la API muestra un error claro y permite reintentar", async () => {
  vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
  render(<Portada />, { wrapper: DatosNuevos });
  expect(await screen.findByRole("alert")).toHaveTextContent("StatsPro no responde");

  simularApi({ "GET /api/sesion": { cuerpo: SESION } });
  await userEvent.click(screen.getByRole("button", { name: "Reintentar" }));
  await waitFor(() => expect(router.replace).toHaveBeenCalledWith("/inicio"));
});
