import { randomUUID } from "node:crypto";
import path from "node:path";

import { expect, test } from "./app";

const CAPTURAS = process.env.CAPTURAS; // con una carpeta, guarda como se ve cada pantalla

test("cargar un partido entero, editarlo y eliminarlo", async ({ page, api }) => {
  const foto = async (nombre: string) => {
    if (CAPTURAS) await page.screenshot({ path: path.join(CAPTURAS, `${nombre}.png`), fullPage: true });
  };
  await api.registrar();
  const club = await api.usarClubNuevo();
  const sufijo = randomUUID().slice(0, 8); // la base es la misma para todos los tests
  const rival = `Molino ${sufijo}`;
  const { idClub } = await (await page.request.get("/api/sesion", { headers: { Authorization: "Bearer token-e2e" } }))
    .json()
    .then((sesion) => sesion.club_activo);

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
    fechaPresentacion: "2026-03-01",
  });
  const jugadores = ["Ana", "Bea", "Eva", "Mia", "Sol"].map((nombre) => `${nombre} Prueba${sufijo}`);
  const idJugadores: number[] = [];
  for (const completo of jugadores) {
    const [nombre, apellido] = completo.split(" ");
    const { id } = await api.crear<{ id: number }>(`/api/clubes/${idClub}/jugadores`, {
      nombre,
      apellido,
      anioNacimiento: 2013,
      fechaDesde: "2026-03-01",
    });
    idJugadores.push(id);
  }
  await page.request.post(`/api/inscripciones/${idInscripcion}/jugadores`, {
    headers: { Authorization: "Bearer token-e2e" },
    data: { idJugadores },
  });

  // Paso 1: la inscripcion ya viene elegida, porque es la unica
  await page.goto("/inicio/");
  await expect(page.getByText("Todavía no cargaste partidos de este club.")).toBeVisible();
  await page.getByRole("link", { name: "Cargar partido" }).click();
  await page.getByLabel("Rival").fill(rival);
  await page.getByLabel("Fecha").fill("2026-05-01");
  await foto("1-datos");
  await page.getByRole("button", { name: "Siguiente" }).click();

  // Paso 2, solo con el teclado: Enter baja a la fila de abajo y las flechas van al costado
  const celda = (jugador: string, columna: string) => page.getByLabel(`${jugador}, ${columna}`, { exact: true });
  await celda(jugadores[0], "T2C").click();
  for (const valor of ["6", "5", "4", "3", "2"]) await page.keyboard.type(`${valor}\n`);
  await celda(jugadores[0], "T2L").click();
  for (const valor of ["9", "8", "7", "6", "1"]) await page.keyboard.type(`${valor}\n`);
  await celda(jugadores[0], "dorsal").fill("00");
  await celda(jugadores[0], "titular").check();
  await celda(jugadores[0], "Min").fill("32:15");
  await page.getByLabel(`${rival}, PTS`, { exact: true }).fill("31");
  await page.getByRole("button", { name: "Siguiente" }).click();

  // El error dice quien y donde, y el foco va a la celda
  await expect(page.getByText(`${jugadores[4]}: T2C (2) es mayor que T2L (1)`)).toBeVisible();
  await expect(celda(jugadores[4], "T2C")).toBeFocused();
  await foto("2-planilla-con-error");
  await celda(jugadores[4], "T2L").fill("2");
  for (const [equipo, puntos] of [
    [club, ["10", "12", "8", "10"]],
    [rival, ["9", "7", "8", "7"]],
  ] as const) {
    for (const [i, valor] of puntos.entries()) await page.getByLabel(`${equipo}, Q${i + 1}`).fill(valor);
  }
  const marcador = page.getByRole("status", { name: "Marcador" });
  await expect(marcador).toHaveText(`${club} 40 - 31 ${rival}`);
  await expect(marcador).toBeInViewport({ ratio: 1 }); // los cuartos estan al final: el marcador baja con la pantalla
  await page.getByRole("button", { name: "Siguiente" }).click();

  await expect(page.getByText(`«${rival}» no existe todavía`)).toBeVisible();
  await foto("3-confirmar");
  await page.getByRole("button", { name: "Guardar partido" }).click();

  const fila = page.getByRole("link", { name: rival });
  await expect(fila).toContainText("40 - 31");
  await expect(fila).toContainText("Victoria");
  await foto("4-partidos");
  await fila.click();
  await expect(page.getByRole("heading", { name: `${club} vs ${rival}: Victoria por 9` })).toBeVisible();
  // La barra deja ver el estadio, y al bajar se vuelve solida para tapar lo que pasa por detras
  const barra = page.getByRole("banner");
  await expect(barra).toHaveCSS("background-color", "rgba(0, 0, 0, 0)");
  await page.mouse.wheel(0, 300);
  await expect(barra).toHaveCSS("background-color", "rgb(12, 22, 20)");
  const boxscore = page.getByRole("table", { name: `Boxscore de ${club}` });
  await expect(boxscore.getByRole("row", { name: jugadores[0] })).toContainText("32:15");
  await foto("5-detalle");

  // Editar arranca con lo guardado. Recargar tambien anda: el partido esta en la direccion
  await page.getByRole("link", { name: "Editar partido" }).click();
  await expect(page).toHaveURL(/\/partidos\/editar\/\?id=\d+$/);
  await page.reload();
  await expect(page.getByLabel("Rival")).toHaveValue(rival);
  await page.getByRole("button", { name: "Siguiente" }).click();
  await expect(celda(jugadores[0], "dorsal")).toHaveValue("00");
  await expect(page.getByLabel(`${rival}, Q4`)).toHaveValue("7");
  await celda(jugadores[0], "AST").fill("5");
  await page.getByRole("radio", { name: "Boxscore por jugador" }).check();
  await foto("6-rival-por-jugador");
  await page.getByRole("radio", { name: "Solo totales o resultado" }).check();
  await page.getByRole("button", { name: "Siguiente" }).click();
  await expect(page.getByText("Ya cargaste un partido")).toBeHidden(); // es el mismo que se edita
  await page.getByRole("button", { name: "Guardar cambios" }).click();
  await expect(fila).toHaveCount(1);

  await page.getByRole("link", { name: "Inicio" }).click();
  await expect(page.getByRole("table", { name: "Promedios por partido" }).getByRole("row", { name: jugadores[0] })).toContainText("5,0");
  await foto("7-inicio");
  await page.getByRole("link", { name: jugadores[0] }).first().click();
  await expect(page.getByRole("heading", { name: jugadores[0] })).toBeVisible();
  await page.getByRole("radio", { name: "Partidos" }).check();
  await expect(page.getByRole("table", { name: "Historial de partidos" }).getByRole("row", { name: rival })).toBeVisible();
  await foto("8-ficha");
  await page.getByRole("link", { name: "Inicio" }).click();
  await page.getByRole("link", { name: "Ver el partido" }).click();
  await page.getByRole("button", { name: "Eliminar partido" }).click();
  await page.getByRole("dialog").getByRole("button", { name: "Eliminar" }).click();
  await expect(page.getByText("Todavía no cargaste partidos de este club.")).toBeVisible();
});
