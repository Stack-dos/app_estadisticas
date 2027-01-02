import { CLAVE, expect, test } from "./app";

test("crear la cuenta, salir y volver a entrar", async ({ page }) => {
  await page.goto("/#t=token-e2e");
  await expect(page).toHaveURL("/login/"); // y el token ya no esta en la direccion
  await page.getByRole("link", { name: "Crear cuenta" }).click();
  const email = `${Date.now()}@prueba.com`;
  await page.getByLabel("Nombre").fill("Ana");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Contraseña", { exact: true }).fill(CLAVE);
  await page.getByRole("button", { name: "Registrarme" }).click();
  await expect(page).toHaveURL("/inicio/");

  await page.getByRole("button", { name: "Cerrar sesión" }).click();
  await expect(page).toHaveURL("/login/");

  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Contraseña", { exact: true }).fill("otra-clave");
  await page.keyboard.press("Enter");
  await expect(page.getByRole("main").getByRole("alert")).toContainText("Email o contraseña incorrectos");

  await page.getByLabel("Contraseña", { exact: true }).fill(CLAVE);
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL("/inicio/");
});

test("sin sesion, una pantalla interna lleva al login", async ({ page }) => {
  await page.goto("/jugadores/");
  await expect(page).toHaveURL("/login/");
});

test("con sesion, el login lleva a Inicio", async ({ page, api }) => {
  await api.registrar();
  await page.goto("/login/");
  await expect(page).toHaveURL("/inicio/");
});

test("moverse por el menu no recarga la pagina ni pide archivos que no existen", async ({ page, api }) => {
  const fallidos: string[] = [];
  page.on("response", (respuesta) => {
    if (respuesta.status() >= 400) fallidos.push(respuesta.url());
  });
  await api.registrar();
  await page.goto("/inicio/");
  await page.evaluate(() => Object.assign(window, { sinRecargar: true }));

  for (const seccion of ["Mis clubes", "Importar planilla"]) {
    await page.getByRole("link", { name: seccion }).click();
    await expect(page.getByRole("heading", { name: seccion })).toBeVisible();
  }

  expect(await page.evaluate(() => "sinRecargar" in window)).toBe(true);
  expect(fallidos).toEqual([]);
});
