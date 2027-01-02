import { existsSync } from "node:fs";

import { render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import { Menu } from "@/components/menu";
import { DESTINOS, destinoDe } from "@/lib/destinos";

vi.mock("next/navigation", () => ({ usePathname: () => "/partidos/importar/" }));

it("marca solo la seccion actual", () => {
  render(<Menu />);
  const marcados = screen.getAllByRole("link").filter((enlace) => enlace.getAttribute("aria-current") === "page");
  expect(marcados.map((enlace) => enlace.textContent)).toEqual(["Importar planilla"]);
});

it.each([
  ["/partidos", "Partidos"],
  ["/partidos/ver/", "Partidos"],
  ["/jugadores/ver/", "Jugadores"],
  ["/partidos/importar", "Importar planilla"],
  ["/categorias", "Torneos"],
  ["/guia", undefined],
  ["/", undefined],
])("%s pertenece a %s", (ruta, texto) => {
  expect(destinoDe(ruta)?.texto).toBe(texto);
});

it.each(DESTINOS.map((d) => d.ruta))("%s tiene su pantalla", (ruta) => {
  expect(existsSync(`app/(interna)${ruta}/page.tsx`)).toBe(true);
});
