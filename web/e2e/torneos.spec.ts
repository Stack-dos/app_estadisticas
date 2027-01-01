import { randomUUID } from "node:crypto";
import path from "node:path";

import { expect, test } from "./app";

const FIXTURES = path.join(__dirname, "../../tests/integration/fixtures");

test("armar un torneo: categoria, competencia, inscripcion, lista e importacion", async ({ page, api }) => {
  await api.registrar();
  const club = await api.usarClubNuevo();
  const sufijo = randomUUID().slice(0, 8); // la base es la misma para todos los tests
  const [categoria, otra, competencia] = [`U13 ${sufijo}`, `U15 ${sufijo}`, `Apertura ${sufijo}`];
  const pestana = (nombre: string) =>
    page.getByRole("navigation", { name: "Torneos" }).getByRole("link", { name: nombre }).click();

  await page.goto("/jugadores/");
  await page.getByRole("button", { name: "Nuevo jugador" }).click();
  await page.getByLabel("Nombre", { exact: true }).fill("Juan");
  await page.getByLabel("Apellido").fill(`Pérez ${sufijo}`);
  await page.getByRole("button", { name: "Registrar jugador" }).click();
  await expect(page.getByRole("row", { name: `Juan Pérez ${sufijo}` })).toBeVisible();

  await page.getByRole("link", { name: "Torneos" }).click();
  await pestana("Categorías");
  for (const nombre of [categoria, otra]) {
    await page.getByLabel("Nombre de la categoría").fill(nombre);
    await page.keyboard.press("Enter");
    await expect(page.getByRole("row", { name: nombre })).toBeVisible();
  }

  await pestana("Competencias");
  await page.getByLabel("Nombre de la competencia").fill(competencia);
  await page.getByLabel("Año", { exact: true }).fill("2026");
  await page.getByRole("checkbox", { name: categoria }).check();
  await page.getByRole("button", { name: "Crear competencia" }).click();
  const fila = page.getByRole("row", { name: competencia });
  await expect(fila).toContainText(categoria);

  await pestana("Inscripciones");
  await page.getByLabel("Competencia", { exact: true }).selectOption(`${competencia} (2026)`);
  await page.getByLabel("Categoría", { exact: true }).selectOption(categoria);
  await page.getByRole("checkbox", { name: "Agregar todo el plantel a la lista" }).check();
  await page.getByRole("button", { name: "Inscribir club" }).click();
  await expect(page.getByRole("status")).toHaveText("Club inscripto. Se agregó 1 jugador a la lista.");
  await expect(page.getByLabel("Competencia", { exact: true })).toHaveValue("");
  await expect(page.getByRole("row", { name: competencia })).toContainText("1");

  // Todo o nada: la categoria con un inscripto no se puede quitar, y la otra tampoco queda agregada
  await pestana("Competencias");
  await page.getByRole("button", { name: `Categorías de ${competencia} (2026)` }).click();
  const dialogo = page.getByRole("dialog");
  await dialogo.getByRole("checkbox", { name: categoria }).uncheck();
  await dialogo.getByRole("checkbox", { name: otra }).check();
  await dialogo.getByRole("button", { name: "Guardar" }).click();
  await expect(dialogo.getByRole("alert")).toContainText("ya tiene clubes inscriptos");
  await dialogo.getByRole("button", { name: "Cancelar" }).click();
  await page.reload();
  await expect(fila).toContainText(categoria);
  await expect(fila).not.toContainText(otra);

  await pestana("Listas de buena fe");
  await page.getByRole("button", { name: `Quitar a Juan Pérez ${sufijo}` }).click();
  await expect(page.getByText("Esta lista todavía no tiene jugadores")).toBeVisible();
  await page.getByRole("checkbox", { name: `Juan Pérez ${sufijo}` }).check();
  await page.getByRole("button", { name: "Agregar seleccionados (1)" }).click();
  await expect(page.getByRole("status")).toHaveText("Se agregó 1 jugador a la lista.");

  // El Excel se importa al club activo; el PDF es el mismo listado, asi que despues ya estan todos
  const archivo = page.getByLabel("Archivo de la lista");
  await archivo.setInputFiles(path.join(FIXTURES, "listado_jugadores_anonimo.xlsx"));
  await expect(page.getByText("todavía no se guardó nada")).toBeVisible();
  await page.getByLabel("Club", { exact: true }).selectOption(`Club activo: ${club}`);
  await expect(page.getByText(`elegiste «${club}»`)).toBeVisible();
  await expect(page.getByRole("status")).toContainText("a la lista");
  await page.getByRole("button", { name: "Confirmar importación" }).click();
  await expect(page.getByRole("status")).toContainText(`Importación completada para ${club}`);
  await expect(page.getByRole("row", { name: `Juan Pérez ${sufijo}` })).toBeVisible();

  await archivo.setInputFiles(path.join(FIXTURES, "listado_jugadores_anonimo.pdf"));
  await page.getByLabel("Club", { exact: true }).selectOption(`Club activo: ${club}`);
  await expect(page.getByRole("status")).toHaveText("No hay jugadores para agregar");
  await page.getByRole("button", { name: "Descartar" }).click();

  await page.getByRole("button", { name: "Vaciar lista" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Vaciar lista" }).click();
  await expect(page.getByText("Esta lista todavía no tiene jugadores")).toBeVisible();
  await page.getByRole("button", { name: "Dar de baja inscripción" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Dar de baja" }).click();
  await expect(page.getByRole("link", { name: "Ir a Inscripciones" })).toBeVisible();
});
