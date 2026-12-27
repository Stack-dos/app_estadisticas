import { randomUUID } from "node:crypto";

import { test as base, expect } from "@playwright/test";

const TOKEN = "token-e2e"; // el de servidor.py
export const CLAVE = "clave-larga-1";

/** Lo que un test hace directo contra la API, para llegar rapido a la pantalla que quiere probar. */
export interface Api {
  registrar: () => Promise<{ email: string }>;
}

/**
 * El `test` de todos los E2E. Cada uno arranca sin sesion y con la ventana ya conectada (`/#t=<token>`), y crea sus
 * datos con nombres al azar: la base es la misma para todos.
 */
export const test = base.extend<{ api: Api }>({
  api: [
    async ({ page, playwright, baseURL }, usar) => {
      const pedidos = await playwright.request.newContext({
        baseURL,
        extraHTTPHeaders: { Authorization: `Bearer ${TOKEN}` },
      });
      expect((await pedidos.delete("/api/sesion")).status()).toBe(204);
      await page.addInitScript((token) => sessionStorage.setItem("statspro.token", token), TOKEN);
      await usar({
        registrar: async () => {
          const email = `${randomUUID()}@prueba.com`;
          const respuesta = await pedidos.post("/api/usuarios", { data: { nombre: "Ana", email, password: CLAVE } });
          expect(respuesta.status()).toBe(201);
          return { email };
        },
      });
      await pedidos.dispose();
    },
    { auto: true },
  ],
});

export { expect };
