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

test("con muchos partidos, el gráfico no aplasta la tarjeta de al lado", async ({ page, api }) => {
  await page.setViewportSize({ width: 1920, height: 1080 });
  await api.registrar();
  await api.usarClubNuevo();
  const sufijo = randomUUID().slice(0, 8);
  const sesion = await page.request.get("/api/sesion", { headers: { Authorization: "Bearer token-e2e" } });
  const { idClub } = (await sesion.json()).club_activo;
  const { idCategoria } = await api.crear<{ idCategoria: number }>("/api/categorias", { nombre: `U13 ${sufijo}` });
  const { idCompetencia } = await api.crear<{ idCompetencia: number }>("/api/competencias", {
    nombre: `Apertura ${sufijo}`,
    anio: 2026,
    idCategorias: [idCategoria],
  });
  const { idInscripcion } = await api.crear<{ idInscripcion: number }>("/api/inscripciones", {
    idClub,
    idCompetencia,
    idCategoria,
    fechaPresentacion: "2026-01-01",
  });
  const { id } = await api.crear<{ id: number }>(`/api/clubes/${idClub}/jugadores`, {
    nombre: "Ana",
    apellido: `Prueba${sufijo}`,
    anioNacimiento: 2013,
    fechaDesde: "2026-01-01",
  });
  await page.request.post(`/api/inscripciones/${idInscripcion}/jugadores`, {
    headers: { Authorization: "Bearer token-e2e" },
    data: { idJugadores: [id] },
  });
  const { idClub: idRival } = await api.crear<{ idClub: number }>("/api/clubes", { nombre: `Molino ${sufijo}` });
  for (let i = 0; i < 44; i++) {
    await api.crear("/api/partidos", {
      partido: {
        fecha: new Date(Date.UTC(2026, 1, 1 + i)).toISOString().slice(0, 10),
        idCompetencia,
        idCategoria,
        idClubLocal: idClub,
        idClubVisitante: idRival,
      },
      boxscore_propio: { idClub, estadisticas: [{ idJugador: id, puntos: 2 + 2 * (i % 9), t2c: 1 + (i % 9), t2l: 10, minutosJugados: 20 }] },
      rival_totales: { idClub: idRival, puntos: 1 },
    });
  }

  await page.goto(`/jugadores/ver/?id=${id}`);
  const tarjeta = (titulo: string) => page.locator("section").filter({ has: page.getByRole("heading", { name: titulo }) });
  const barras = page.getByRole("list", { name: "Puntos por partido" }).getByRole("listitem");
  await expect(barras).toHaveCount(44);
  await expect(barras.last()).toBeInViewport(); // si no entran todos, se ven los mas nuevos
  await expect(barras.first()).not.toBeInViewport();
  await barras.first().scrollIntoViewIfNeeded(); // y a los viejos se llega desplazando
  await expect(barras.first()).toBeInViewport();
  const grafico = (await tarjeta("Partido a partido").boundingBox())!;
  const marcas = (await tarjeta("Sus mejores marcas").boundingBox())!;
  expect(grafico.width / marcas.width).toBeCloseTo(1.45, 1); // las columnas de la ficha
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(0);
});

test("en los posibles duplicados, los segundos nombres quedan en la misma columna", async ({ page, api }) => {
  await api.registrar();
  await api.usarClubNuevo();
  const sufijo = randomUUID().slice(0, 8);
  for (const apellido of [`Paz${sufijo}`, `Gonzalez Schiebel${sufijo}`]) {
    for (let i = 0; i < 2; i++) await api.crear("/api/jugadores", { nombre: "Ana", apellido });
  }
  await page.goto("/jugadores/");
  await page.getByRole("radio", { name: "En todos los clubes" }).check();
  await page.getByText(/^Posibles duplicados \(\d+\)/).click();
  const segundo = async (apellido: string) =>
    (await page.getByRole("listitem").getByText(`Ana ${apellido}${sufijo}`, { exact: true }).nth(1).boundingBox())!.x;
  expect(await segundo("Paz")).toBe(await segundo("Gonzalez Schiebel"));
});
