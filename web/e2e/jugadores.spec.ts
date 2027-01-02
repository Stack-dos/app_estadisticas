import { randomUUID } from "node:crypto";

import { expect, test } from "./app";

test("cargar un jugador, corregirlo, darlo de baja y volver a sumarlo sin duplicarlo", async ({ page, api }) => {
  await api.registrar();
  const club = await api.usarClubNuevo();
  const apellido = `Pérez ${randomUUID().slice(0, 8)}`; // la base es la misma para todos los tests
  await page.goto("/jugadores/");
  await expect(page.getByText("Este club todavía no tiene jugadores")).toBeVisible();

  async function darDeAlta(nombre: string) {
    await page.getByRole("button", { name: "Nuevo jugador" }).click();
    await page.getByLabel("Nombre", { exact: true }).fill(nombre);
    await page.getByLabel("Apellido").fill(apellido);
    await page.getByRole("button", { name: "Registrar jugador" }).click();
  }
  const fila = (nombre: string) => page.getByRole("row", { name: `${nombre} ${apellido}` });

  await darDeAlta("Jaun");
  await expect(fila("Jaun")).toBeVisible();

  await page.getByRole("button", { name: `Editar a Jaun ${apellido}` }).click();
  await page.getByLabel("Nombre", { exact: true }).fill("Juan");
  await page.getByLabel("Año de nacimiento").fill("2010");
  await page.keyboard.press("Enter");
  await expect(fila("Juan")).toContainText("2010");

  await page.getByRole("button", { name: `Dar de baja a Juan ${apellido}` }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Dar de baja" }).click();
  await expect(fila("Juan")).toBeHidden();
  await page.getByRole("radio", { name: "En todos los clubes" }).check();
  await expect(fila("Juan")).toContainText("Sin club");
  await page.getByRole("radio", { name: "Del club" }).check();

  // El vinculo nuevo no puede empezar el mismo dia que el anterior: lo dice la API y se corrige
  await darDeAlta("Juan");
  await page.getByRole("button", { name: `Sumarlo a ${club}` }).click();
  await expect(page.getByRole("dialog").getByRole("alert")).toContainText("elegí una fecha posterior");
  await page.getByRole("button", { name: "Volver" }).click();
  await page.getByLabel("Fecha de ingreso").fill("2099-01-01");
  await page.getByRole("button", { name: "Registrar jugador" }).click();
  await page.getByRole("button", { name: `Sumarlo a ${club}` }).click();
  await expect(fila("Juan")).toHaveCount(1);
  await expect(page.getByRole("dialog")).toBeHidden();
});

test("fusionar a dos que se llaman igual y a uno con apodo", async ({ page, api }) => {
  await api.registrar();
  await api.usarClubNuevo();
  const apellido = `Pérez ${randomUUID().slice(0, 8)}`;
  await page.goto("/jugadores/");

  async function darDeAlta(nombre: string, anio = "") {
    await page.getByRole("button", { name: "Nuevo jugador" }).click();
    await page.getByLabel("Nombre", { exact: true }).fill(nombre);
    await page.getByLabel("Apellido").fill(apellido);
    await page.getByLabel("Año de nacimiento").fill(anio);
    await page.getByRole("button", { name: "Registrar jugador" }).click();
  }
  const fila = (nombre: string) => page.getByRole("row", { name: `${nombre} ${apellido}` });
  const dialogo = page.getByRole("dialog");

  await darDeAlta("Lucas");
  await expect(fila("Lucas")).toBeVisible();
  await darDeAlta("LUCAS", "2010");
  await page.getByRole("button", { name: "Es otra persona: crearlo" }).click();
  await darDeAlta("Luquitas");
  await expect(fila("Luquitas")).toBeVisible();
  await page.getByRole("radio", { name: "En todos los clubes" }).check();

  await page.getByText(/^Posibles duplicados \(\d+\)/).click(); // la base es de todos los tests: puede haber otros
  await page.getByRole("button", { name: new RegExp(`^Fusionar los dos Lucas ${apellido}`, "i") }).click();
  await dialogo.getByRole("radio", { name: `Lucas ${apellido}`, exact: false }).first().check();
  await expect(dialogo.getByText("1 vínculo con clubes")).toBeVisible();
  await dialogo.getByRole("button", { name: "Fusionar" }).click();
  await expect(dialogo).toBeHidden();
  await expect(page.getByRole("button", { name: new RegExp(`^Fusionar los dos Lucas ${apellido}`, "i") })).toHaveCount(0);
  await expect(fila("Lucas")).toHaveCount(1);
  await expect(fila("Lucas")).toContainText("2010"); // el año del que lo tenia

  await page.getByRole("button", { name: new RegExp(`^Fusionar a Lucas ${apellido} con otro`, "i") }).click();
  await dialogo.getByLabel("Buscar al otro jugador").fill(`luquitas ${apellido}`);
  await dialogo.getByRole("button", { name: `Luquitas ${apellido}` }).click();
  await dialogo.getByRole("button", { name: "Fusionar" }).click();
  await expect(dialogo).toBeHidden();
  await expect(fila("Luquitas")).toHaveCount(0);
  await expect(fila("Lucas")).toHaveCount(1);
});
