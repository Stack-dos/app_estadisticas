import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";

import VerJugador from "@/app/(interna)/jugadores/ver/page";
import type { FilaBoxscore, PartidoResumen } from "@/lib/api/partidos";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const { busqueda } = vi.hoisted(() => ({ busqueda: { actual: "id=1" } }));
vi.mock("next/navigation", () => ({ useSearchParams: () => new URLSearchParams(busqueda.actual) }));
beforeEach(() => void (busqueda.actual = "id=1"));

const partido = (idPartido: number, anio: number, datos: Partial<PartidoResumen> = {}): PartidoResumen => ({
  idPartido, fecha: `${anio}-05-0${idPartido}`, estadio: null, competencia: "Apertura", anioCompetencia: anio,
  categoria: "U13", clubLocal: "Atenas", clubVisitante: "Unión", puntosLocal: 60, puntosVisitante: 50, ...datos,
});
const fila = (idPartido: number, puntos: number, datos: Partial<FilaBoxscore> = {}): FilaBoxscore => ({
  idPartido, idJugador: 1, idClub: 7, nombreJugador: "Ana Gómez", nombreClub: "Atenas", minutosJugados: 20, puntos,
  t2c: 0, t2l: 0, t3c: 0, t3l: 0, t1c: 0, t1l: 0, rebotesDef: 0, rebotesOf: 0, rebotesTotales: 0, asistencias: 0,
  recuperos: 0, perdidas: 0, taponesRecibidos: 0, taponesRealizados: 0, faltasRecibidas: 0, faltasCometidas: 0, ...datos,
});

const BASE = {
  "GET /api/sesion": { cuerpo: SESION },
  "GET /api/jugadores": {
    cuerpo: [
      { id: 1, nombre_completo: "Ana Gómez", anioNacimiento: 2012, club: "Atenas" },
      { id: 2, nombre_completo: "Eva Paz", anioNacimiento: 2012, club: "Atenas" },
      { id: 3, nombre_completo: "Luz Rey", anioNacimiento: 2012, club: "Pesca" },
    ],
  },
  "GET /api/clubes/7/lideres": {
    // Promedian 4,7 y 9 puntos, y 1 y 1 rebotes. La tercera hizo 30 en un solo partido: no entra en la comparacion
    cuerpo: [
      { idJugador: 3, partidosJugados: 1, puntos: 30, rebotesOf: 9, rebotesDef: 0, asistencias: 9 },
      { idJugador: 2, partidosJugados: 4, puntos: 36, rebotesOf: 4, rebotesDef: 0, asistencias: 0 },
      { idJugador: 1, partidosJugados: 3, puntos: 14, rebotesOf: 1, rebotesDef: 2, asistencias: 0 },
    ],
  },
  "GET /api/partidos": {
    // En el segundo su club es visitante: el rival es el local, y perdio
    cuerpo: [partido(1, 2025), partido(2, 2026, { clubLocal: "Pesca", clubVisitante: "Atenas" }), partido(3, 2026)],
  },
  "GET /api/jugadores/1/boxscore": {
    cuerpo: [fila(1, 4, { t2c: 2, t2l: 4 }), fila(2, 10, { t2c: 5, t2l: 6, rebotesTotales: 3, dorsal: "7" }), fila(3, 0)],
  },
};
function mostrar(extra: Parameters<typeof simularApi>[0] = {}) {
  simularApi({ ...BASE, ...extra });
  render(<VerJugador />, { wrapper: DatosNuevos });
}
const ver = async (pestana: string) => userEvent.click(await screen.findByRole("radio", { name: pestana }));
const celdas = (tabla: string, indice: number) =>
  within(within(screen.getByRole("table", { name: tabla })).getAllByRole("row")[indice])
    .getAllByRole("cell")
    .map((celda) => celda.textContent);

it("muestra promedios, totales y los partidos del mas nuevo al mas viejo, con el rival de cada uno", async () => {
  mostrar();
  expect(await screen.findByRole("heading", { name: "Ana Gómez" })).toBeInTheDocument();
  expect(screen.getByText("Atenas · Camiseta 7 · Nació en 2012")).toBeInTheDocument();
  await waitFor(() =>
    expect(screen.getByLabelText("Promedios por partido")).toHaveTextContent(
      "Partidos3Puntos4,72.º del equipoRebotes1,01.º del equipoAsistencias0,01.º del equipo",
    ),
  );
  expect(celdas("Promedios y totales", 1).slice(0, 5)).toEqual(["Promedio", "20:00", "4,7", "2,3", "3,3"]);
  expect(celdas("Promedios y totales", 2).slice(0, 5)).toEqual(["Total", "60:00", "14", "7", "10"]);
  await ver("Partidos");
  const historial = [1, 2, 3].map((i) => celdas("Historial de partidos", i).slice(1, 3).join(" "));
  expect(historial).toEqual([
    expect.stringContaining("Unión Victoria"),
    expect.stringContaining("Pesca Derrota"),
    expect.stringContaining("Unión Victoria"),
  ]);
});

it("el grafico tiene una barra por partido, del mas viejo al mas nuevo, y lleva a cada uno", async () => {
  mostrar();
  const barras = within(await screen.findByRole("list", { name: "Puntos por partido" })).getAllByRole("link");
  expect(barras.map((barra) => barra.textContent)).toEqual(["4", "10", "0"]);
  expect(barras[1]).toHaveAccessibleName("2026-05-02, contra Pesca: 10 puntos");
  expect(barras[1]).toHaveAttribute("href", "/partidos/ver?id=2");

  await ver("Rebotes");
  const rebotes = within(screen.getByRole("list", { name: "Rebotes por partido" })).getAllByRole("link");
  expect(rebotes.map((barra) => barra.textContent)).toEqual(["0", "3", "0"]);
});

it("elegir una temporada recalcula todo con sus partidos", async () => {
  mostrar();
  await userEvent.click(await screen.findByRole("radio", { name: "2026" }));
  expect(screen.getByLabelText("Promedios por partido")).toHaveTextContent(
    "Partidos2Puntos5,0Rebotes1,5Asistencias0,0", // sin puesto: los lideres suman todos los años
  );
  expect(within(screen.getByRole("list", { name: "Puntos por partido" })).getAllByRole("link")).toHaveLength(2);
  await ver("Partidos");
  expect(within(screen.getByRole("table", { name: "Historial de partidos" })).getAllByRole("row")).toHaveLength(3);
});

it("el resumen dice sus marcas, cuando anota mas y cuanto pesa en el equipo", async () => {
  // Un cuarto partido, sin resultado: no cuenta como ganado ni perdido, ni para la parte de los puntos
  const cuarto = partido(4, 2026, { puntosLocal: null, puntosVisitante: null });
  mostrar({
    "GET /api/partidos": { cuerpo: [...BASE["GET /api/partidos"].cuerpo, cuarto] },
    "GET /api/jugadores/1/boxscore": { cuerpo: [...BASE["GET /api/jugadores/1/boxscore"].cuerpo, fila(4, 10)] },
  });
  const tarjeta = async (titulo: string) => (await screen.findByRole("heading", { name: titulo })).closest("section");
  // Hizo 10 puntos dos veces: vale el mas reciente. Sin asistencias no hay marca
  expect(await tarjeta("Sus mejores marcas")).toHaveTextContent(
    /marcas10 Puntoscontra Unión, 04\/05\/20263 Rebotescontra Pesca, 02\/05\/2026$/,
  );
  const grupos = within(screen.getByRole("list", { name: "Cuándo anota más" })).getAllByRole("listitem");
  expect(grupos.map((grupo) => grupo.textContent)).toEqual([
    "De local3 partidos  4,7",
    "De visitante1 partido  10,0",
    "Cuando ganan2 partidos  2,0",
    "Cuando pierden1 partido  10,0",
  ]);
  // 14 de los 170 puntos de su equipo. Promedia 6 y en los ultimos tres 6,7
  expect(screen.getByLabelText("Su peso en el equipo")).toHaveTextContent(
    "Parte de los puntos del equipo8,2 %Minutos por partido20:00Puntos en los últimos 3, contra su promedio+0,7",
  );
});

it("si jugo en dos clubes no dice el puesto", async () => {
  mostrar({ "GET /api/jugadores/1/boxscore": { cuerpo: [fila(1, 4), fila(2, 10, { idClub: 9, nombreClub: "Pesca" })] } });
  expect(await screen.findByLabelText("Promedios por partido")).toHaveTextContent("Puntos7,0Rebotes");
});

it("los compañeros son los de su club, y cada uno lleva a su ficha", async () => {
  mostrar();
  const enlaces = within(await screen.findByRole("navigation", { name: "Compañeros" })).getAllByRole("link");
  expect(enlaces.map((enlace) => enlace.textContent)).toEqual(["Eva Paz"]);
  expect(enlaces[0]).toHaveAttribute("href", "/jugadores/ver?id=2");
});

it("sin partidos lo dice, y no muestra promedios ni temporadas", async () => {
  mostrar({ "GET /api/jugadores/1/boxscore": { cuerpo: [] } });
  expect(await screen.findByText("Todavía no tiene partidos con estadísticas.")).toBeInTheDocument();
  expect(screen.queryByLabelText("Promedios por partido")).not.toBeInTheDocument();
  expect(screen.queryByRole("radio")).not.toBeInTheDocument();
});

it.each(["id=99", "id=abc", ""])("con la direccion «%s» dice que no se encontro", async (direccion) => {
  busqueda.actual = direccion;
  mostrar({ "GET /api/jugadores/99/boxscore": { cuerpo: [] } });
  expect(await screen.findByText(/No se encontró el jugador/)).toBeInTheDocument();
});
