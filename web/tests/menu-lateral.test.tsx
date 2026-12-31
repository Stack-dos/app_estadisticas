import { existsSync } from "node:fs";

import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { MenuLateral } from "@/components/menu-lateral";
import { DESTINOS, destinoDe } from "@/lib/destinos";

vi.mock("next/navigation", () => ({ usePathname: () => "/partidos/importar/" }));

it("marca solo la seccion actual", () => {
  render(<MenuLateral />);
  const marcados = screen.getAllByRole("link").filter((enlace) => enlace.getAttribute("aria-current") === "page");
  expect(marcados.map((enlace) => enlace.textContent)).toEqual(["Importar planilla"]);
});

it.each([
  ["/partidos", "Partidos"],
  ["/partidos/ver/", "Partidos"],
  ["/partidos/importar", "Importar planilla"],
  ["/categorias", "Torneos"],
  ["/guia", undefined],
  ["/", undefined],
])("%s pertenece a %s", (ruta, texto) => {
  expect(destinoDe(ruta)?.texto).toBe(texto);
});

it.each([...DESTINOS.map((d) => d.ruta), "/guia"])("%s tiene su pantalla", (ruta) => {
  expect(existsSync(`app/(interna)${ruta}/page.tsx`)).toBe(true);
});
