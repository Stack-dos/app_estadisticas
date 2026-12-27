import { defineConfig, devices } from "@playwright/test";

const PUERTO = 4173;

/** Los tests E2E: un navegador de verdad contra la API real, con una base temporal. Antes hay que correr el build. */
export default defineConfig({
  testDir: "e2e",
  // La API tiene una sola sesion abierta (es para una persona): dos tests a la vez se la pisarian
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  reporter: process.env.CI ? [["github"], ["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: `http://127.0.0.1:${PUERTO}`,
    trace: "retain-on-failure",
    // Windows ya trae Edge: no hay que descargar otro navegador. Es el mismo motor que usa la ventana de la app
    ...devices["Desktop Chrome"],
    channel: process.platform === "win32" ? "msedge" : undefined,
  },
  webServer: {
    command: `uv run python e2e/servidor.py ${PUERTO}`,
    url: `http://127.0.0.1:${PUERTO}`,
    reuseExistingServer: false,
  },
});
