import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

const css = readFileSync("app/globals.css", "utf8");

function colores(selector: string): Record<string, string> {
  const bloque = css.split(`\n${selector} {`)[1].split("\n}")[0];
  return Object.fromEntries([...bloque.matchAll(/--([\w-]+): (#[0-9a-f]{6});/g)].map(([, rol, color]) => [rol, color]));
}

/** Contraste entre dos colores segun la WCAG: de 1 (iguales) a 21 (negro sobre blanco). */
function contraste(uno: string, otro: string): number {
  const luminancia = (color: string) => {
    const [r, g, b] = [1, 3, 5].map((i) => {
      const canal = parseInt(color.slice(i, i + 2), 16) / 255;
      return canal <= 0.04045 ? canal / 12.92 : ((canal + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const [clara, oscura] = [luminancia(uno), luminancia(otro)].sort((a, b) => b - a);
  return (clara + 0.05) / (oscura + 0.05);
}

// Ademas de cada "X" con su "X-foreground"
const PARES_EXTRA = [
  ["background", "muted-foreground"],
  ["card", "muted-foreground"],
  ["background", "destructive"],
  ["card", "destructive"],
  ["background", "primary"],
  ["muted", "destructive"],
  ["popover", "destructive"],
  ["popover", "muted-foreground"],
  ["background", "marca-texto"],
  ["card", "marca-texto"],
  ["muted", "marca-texto"],
];

describe.each([
  ["oscuro", ".dark"],
  ["claro", ":root"],
])("modo %s", (_, selector) => {
  const tema = colores(selector);
  const pares = Object.keys(tema)
    .filter((rol) => `${rol}-foreground` in tema)
    .map((rol) => [rol, `${rol}-foreground`]);

  it.each([["background", "foreground"], ...pares, ...PARES_EXTRA])("%s con %s se lee bien (AA)", (fondo, texto) => {
    expect(contraste(tema[fondo], tema[texto])).toBeGreaterThanOrEqual(4.5);
  });
});

it("los dos modos definen los mismos colores", () => {
  expect(Object.keys(colores(".dark")).sort()).toEqual(Object.keys(colores(":root")).sort());
});
