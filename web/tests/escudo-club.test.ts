import { expect, it } from "vitest";

import { iniciales } from "@/components/escudo-club";

it.each([
  ["Hindú Club", "HC"],
  ["Atenas", "AT"],
  ["Estrella del Sur", "ES"],
  ["Unión de los Andes", "UA"],
  ["La Plata", "LP"],
  ["atenas", "AT"],
  ["  Club Atlético  Unión ", "CA"],
  ["Ñ", "Ñ"],
])("%s se abrevia %s", (nombre, esperado) => expect(iniciales(nombre)).toBe(esperado));
