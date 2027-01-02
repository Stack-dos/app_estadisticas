import { expect, test } from "./app";

test("sin club, Jugadores lleva a crear el primero y despues se puede usar", async ({ page, api }) => {
  await api.registrar();
  await page.goto("/inicio/");
  await page.getByRole("link", { name: "Jugadores" }).click();
  await expect(page).toHaveURL("/clubes/");
  await expect(page.getByText("primero creá un club")).toBeVisible();

  const nombre = `Ceibo ${Date.now()}`;
  await page.getByLabel("Nombre del club").fill(nombre);
  await page.keyboard.press("Enter");
  const fila = page.getByRole("listitem").filter({ hasText: nombre });
  await expect(fila).toContainText("0 categorías, 0 jugadores");
  await fila.getByRole("button", { name: "Usar este club" }).click();

  await expect(page).toHaveURL("/inicio/");
  await expect(page.getByRole("banner")).toContainText(nombre);
  await page.getByRole("banner").getByRole("link", { name: "Jugadores" }).click();
  await expect(page).toHaveURL("/jugadores/");
});

test("la guia se lee sin sesion y desde adentro de la app", async ({ page, api }) => {
  await page.goto("/login/");
  await page.getByRole("link", { name: "¿Cómo se usa?" }).click();
  await expect(page.getByRole("heading", { name: "Cómo se usa StatsPro" })).toBeVisible();
  await page.getByRole("link", { name: "Volver" }).click();
  await expect(page).toHaveURL("/login/");

  await api.registrar();
  await page.goto("/inicio/");
  await page.getByRole("link", { name: "Guía" }).click();
  await expect(page.getByRole("heading", { name: "Cómo se usa StatsPro" })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Secciones" })).toBeVisible();
});
