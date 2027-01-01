import { randomUUID } from "node:crypto";
import path from "node:path";

import { expect, test } from "./app";

const FIXTURES = path.join(__dirname, "../../tests/integration/fixtures");
const CAPTURAS = process.env.CAPTURAS; // con una carpeta, guarda como se ve cada pantalla

test("importar una tanda: un partido revisado, su PDF repetido y otro que ya estaba", async ({ page, api }) => {
  const foto = async (nombre: string) => {
    await page.waitForTimeout(CAPTURAS ? 600 : 0); // que termine la animacion de entrada
    if (CAPTURAS) await page.screenshot({ path: path.join(CAPTURAS, `${nombre}.png`), fullPage: true });
  };
  await api.registrar(); // sin club activo: esta pantalla no lo pide
  const sufijo = randomUUID().slice(0, 8);
  const { idCategoria } = await api.crear<{ idCategoria: number }>("/api/categorias", { nombre: `U15 ${sufijo}` });
  await api.crear("/api/competencias", { nombre: `Liga ${sufijo}`, anio: 2026, idCategorias: [idCategoria] });

  await page.goto("/partidos/importar/");
  await page
    .getByLabel("Planillas de partido")
    .setInputFiles(
      ["planilla_partido_anonima.xlsx", "planilla_partido_anonima.pdf", "planilla_partido_cabb_2024_anonima.xlsx"].map(
        (nombre) => path.join(FIXTURES, nombre),
      ),
    );
  const fila = (archivo: string) =>
    page.getByRole("row").filter({ has: page.getByRole("cell", { name: archivo, exact: true }) });
  const [excel, pdf, cabb] = [
    fila("planilla_partido_anonima.xlsx"),
    fila("planilla_partido_anonima.pdf"),
    fila("planilla_partido_cabb_2024_anonima.xlsx"),
  ];
  await expect(pdf).toContainText("Es el mismo partido que planilla_partido_anonima.xlsx");
  await expect(page.getByText("Leyendo…")).toHaveCount(0);
  await foto("1-tanda");

  await page.getByLabel("Competencia").selectOption(`Liga ${sufijo} (2026)`);
  await page.getByLabel("Categoría").selectOption(`U15 ${sufijo}`);
  await page.getByLabel("Fecha del partido").fill("2026-05-01");

  await excel.getByRole("button", { name: /^Revisar/ }).click();
  await expect(page.getByRole("status")).toHaveText("Lista para importar");
  await foto("2-revision");
  await page.getByRole("button", { name: "Confirmar importación" }).click();
  await expect(page.getByRole("status")).toContainText("Partido importado");
  await expect(excel).toContainText("Importado");

  // El otro es el mismo partido con otro anio en el titulo: entre archivos parece distinto, pero la base lo frena
  await cabb.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Importar seleccionados (1)" }).click();
  await expect(page.getByRole("status")).toContainText("Tanda terminada: 1 importado, 1 ya cargado");
  await expect(cabb).toContainText("Ya cargado");
  await foto("3-terminada");

  // El partido importado aparece en Partidos, con su resultado
  await page.goto("/partidos/");
  await foto("4-partidos");
  await page.goto("/partidos/importar/");

  // Otra vez el mismo archivo: la vista previa avisa que ya esta
  await page.getByLabel("Planillas de partido").setInputFiles(path.join(FIXTURES, "planilla_partido_anonima.xlsx"));
  await page.getByLabel("Competencia").selectOption(`Liga ${sufijo} (2026)`);
  await page.getByLabel("Categoría").selectOption(`U15 ${sufijo}`);
  await page.getByLabel("Fecha del partido").fill("2026-05-01"); // sin la fecha no se puede saber
  await expect(page.getByText("Este partido ya está cargado")).toBeVisible();
  await expect(page.getByRole("button", { name: "Confirmar importación" })).toBeDisabled();
});
