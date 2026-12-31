import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it } from "vitest";

import { BotonTema } from "@/components/boton-tema";
import { CLAVE_TEMA, SCRIPT_TEMA } from "@/lib/tema-script";

const html = document.documentElement;
const correrScript = () => new Function(SCRIPT_TEMA)();

beforeEach(() => html.classList.add("dark")); // asi llega el HTML

it("arranca en oscuro si nunca se eligio un modo", () => {
  correrScript();
  expect(html).toHaveClass("dark");
});

it("pasa a claro, lo recuerda y vuelve a oscuro", async () => {
  render(<BotonTema />);

  await userEvent.click(screen.getByRole("button", { name: "Usar modo claro" }));
  expect(html).not.toHaveClass("dark");
  expect(localStorage.getItem(CLAVE_TEMA)).toBe("claro");

  await userEvent.click(screen.getByRole("button", { name: "Usar modo oscuro" }));
  expect(html).toHaveClass("dark");
});

it("al volver a abrir respeta el modo claro elegido", () => {
  localStorage.setItem(CLAVE_TEMA, "claro");
  correrScript();
  expect(html).not.toHaveClass("dark");
});
