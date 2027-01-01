import { render, screen, within } from "@testing-library/react";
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
  "GET /api/jugadores": { cuerpo: [{ id: 1, nombre_completo: "Ana Gómez", anioNacimiento: 2012, club: "Atenas" }] },
  "GET /api/partidos": {
    // En el segundo su club es visitante: el rival es el local, y perdio
    cuerpo: [partido(1, 2025), partido(2, 2026, { clubLocal: "Pesca", clubVisitante: "Atenas" }), partido(3, 2026)],
  },
  "GET /api/jugadores/1/boxscore": {
    cuerpo: [fila(1, 4, { t2c: 2, t2l: 4 }), fila(2, 10, { t2c: 5, t2l: 6, rebotesTotales: 3 }), fila(3, 0)],
  },
};
function mostrar(extra: Parameters<typeof simularApi>[0] = {}) {
  simularApi({ ...BASE, ...extra });
  render(<VerJugador />, { wrapper: DatosNuevos });
}
const celdas = (tabla: string, indice: number) =>
  within(within(screen.getByRole("table", { name: tabla })).getAllByRole("row")[indice])
    .getAllByRole("cell")
    .map((celda) => celda.textContent);

it("muestra promedios, totales y los partidos del mas nuevo al mas viejo, con el rival de cada uno", async () => {
  mostrar();
  expect(await screen.findByRole("heading", { name: "Ana Gómez" })).toBeInTheDocument();
  expect(screen.getByText("Atenas · Nació en 2012")).toBeInTheDocument();
  expect(screen.getByLabelText("Promedios por partido")).toHaveTextContent(
    "Partidos3Puntos por partido4,7Rebotes por partido1,0Asistencias por partido0,0",
  );
  expect(celdas("Promedios y totales", 1).slice(0, 5)).toEqual(["Promedio", "20:00", "4,7", "2,3", "3,3"]);
  expect(celdas("Promedios y totales", 2).slice(0, 5)).toEqual(["Total", "60:00", "14", "7", "10"]);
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
});

it("elegir una temporada recalcula todo con sus partidos", async () => {
  mostrar();
  await userEvent.click(await screen.findByRole("radio", { name: "2026" }));
  expect(screen.getByLabelText("Promedios por partido")).toHaveTextContent("Partidos2Puntos por partido5,0");
  expect(within(screen.getByRole("list", { name: "Puntos por partido" })).getAllByRole("link")).toHaveLength(2);
  expect(within(screen.getByRole("table", { name: "Historial de partidos" })).getAllByRole("row")).toHaveLength(3);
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
