import { randomUUID } from "node:crypto";

import { test as base, expect } from "@playwright/test";

const TOKEN = "token-e2e"; // el de servidor.py
export const CLAVE = "clave-larga-1";

/** Lo que un test hace directo contra la API, para llegar rapido a la pantalla que quiere probar. */
export interface Api {
  registrar: () => Promise<{ email: string }>;
  /** Crea un club propio y lo deja activo. Hace falta haber registrado una cuenta. */
  usarClubNuevo: () => Promise<string>;
  /** Un POST cualquiera, para crear los datos que el test necesita ya cargados. Devuelve lo que contesto la API. */
  crear: <Datos>(ruta: string, datos: unknown) => Promise<Datos>;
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
        usarClubNuevo: async () => {
          const nombre = `Club ${randomUUID().slice(0, 8)}`;
          const { idClub } = await (await pedidos.post("/api/clubes", { data: { nombre } })).json();
          expect((await pedidos.put("/api/sesion/club", { data: { idClub } })).status()).toBe(200);
          return nombre;
        },
        crear: async (ruta, datos) => {
          const respuesta = await pedidos.post(ruta, { data: datos });
          expect(respuesta.status(), await respuesta.text()).toBe(201);
          return respuesta.json();
        },
      });
      await pedidos.dispose();
    },
    { auto: true },
  ],
});

export { expect };
