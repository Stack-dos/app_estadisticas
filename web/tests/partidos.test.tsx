import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";

import Inicio from "@/app/(interna)/inicio/page";
import Partidos from "@/app/(interna)/partidos/page";
import VerPartido from "@/app/(interna)/partidos/ver/page";
import type { Lider } from "@/lib/api/partidos";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const navegacion = vi.hoisted(() => ({ replace: vi.fn(), push: vi.fn(), busqueda: "id=1" }));
vi.mock("next/navigation", () => ({
  useRouter: () => navegacion,
  useSearchParams: () => new URLSearchParams(navegacion.busqueda),
}));
beforeEach(() => {
  navegacion.replace.mockReset();
  navegacion.busqueda = "id=1";
});

const partido = (idPartido: number, cambio = {}) => ({
  idPartido,
  fecha: `2026-05-0${idPartido}`,
  estadio: null,
  competencia: "Apertura",
  anioCompetencia: 2026,
  categoria: "U13",
  clubLocal: "Atenas",
  clubVisitante: "Unión",
  puntosLocal: 61,
  puntosVisitante: 48,
  ...cambio,
});
const GANADO = partido(1);
const PERDIDO = partido(2, { competencia: "Liga", categoria: "U15", clubLocal: "Unión", clubVisitante: "Atenas" });
const AJENO = partido(3, { clubLocal: "Unión", clubVisitante: "Sur" });

const lider = (idJugador: number, nombreJugador: string, datos: Partial<Lider> = {}): Lider => ({
  idJugador, nombreJugador, partidosJugados: 2, puntos: 0, t2c: 0, t2l: 0, t3c: 0, t3l: 0, t1c: 0, t1l: 0,
  rebotesOf: 0, rebotesDef: 0, asistencias: 0, faltasCometidas: 0, minutos: 40, ultimosPuntos: [], ...datos,
});

const BASE = {
  "GET /api/sesion": { cuerpo: SESION },
  "GET /api/clubes": {
    cuerpo: [
      { idClub: 7, nombre: "Atenas" },
      { idClub: 8, nombre: "Unión" },
    ],
  },
  "GET /api/competencias": {
    cuerpo: [
      { idCompetencia: 1, nombre: "Apertura", anio: 2026, tipo: null },
      { idCompetencia: 2, nombre: "Liga", anio: 2026, tipo: null },
      { idCompetencia: 3, nombre: "Ajena", anio: 2026, tipo: null },
    ],
  },
  "GET /api/competencias/1/categorias": { cuerpo: [] },
  "GET /api/competencias/2/categorias": { cuerpo: [] },
  "GET /api/competencias/3/categorias": { cuerpo: [] },
  "GET /api/categorias": {
    cuerpo: [
      { idCategoria: 1, nombre: "U13" },
      { idCategoria: 2, nombre: "U15" },
    ],
  },
  "GET /api/clubes/7/inscripciones": {
    cuerpo: [
      { idInscripcion: 1, idClub: 7, idCompetencia: 1, idCategoria: 1, idListaBuenaFe: 1 },
      { idInscripcion: 2, idClub: 7, idCompetencia: 2, idCategoria: 2, idListaBuenaFe: 2 },
    ],
  },
  "GET /api/clubes/8/inscripciones": { cuerpo: [] },
  "GET /api/clubes/7/lideres": {
    cuerpo: [
      lider(1, "Ana Gómez", { partidosJugados: 5, puntos: 35, t2c: 13, t2l: 20, t3c: 1, t3l: 1, t1c: 6, t1l: 8, rebotesOf: 3, rebotesDef: 5, asistencias: 3, faltasCometidas: 12 }),
      lider(2, "Eva Paz", { partidosJugados: 10, puntos: 60, t3c: 20, t3l: 50 }),
      lider(3, "Luz Rey", { partidosJugados: 10, puntos: 3, t3c: 1, t3l: 9 }),
    ],
  },
  "GET /api/partidos": { cuerpo: [GANADO, PERDIDO] },
  "GET /api/partidos/2": {
    cuerpo: {
      idPartido: 2, fecha: "2026-05-02", idCompetencia: 2, idCategoria: 2, idClubLocal: 8, idClubVisitante: 7,
      estadio: null, cuartos: [{ idClub: 8, nroCuarto: 1, puntos: 61 }, { idClub: 7, nroCuarto: 1, puntos: 48 }],
    }, // prettier-ignore
  },
  "GET /api/partidos/2/boxscore": { cuerpo: [] },
  "GET /api/partidos/2/totales": { cuerpo: [] },
};
type Respuestas = Parameters<typeof simularApi>[0];
const mostrar = (pantalla: React.ReactElement, extra: Respuestas = {}) => {
  const pedidos = simularApi({ ...BASE, ...extra });
  render(pantalla, { wrapper: DatosNuevos });
  return pedidos;
};
const renglones = () => screen.getAllByRole("link", { name: / - / });

it("Inicio muestra el ultimo partido y los promedios de los lideres", async () => {
  mostrar(<Inicio />);
  // El ultimo es el perdido
  expect(await screen.findByRole("heading", { name: "Último partido: derrota por 13" })).toBeInTheDocument();
  expect(screen.getByText("02/05/2026 · Liga 2026 · U15")).toBeInTheDocument();
  expect(screen.getByRole("list", { name: "Puntos por cuarto" })).toHaveTextContent("Cuarto 1 61 - 48");
  expect(
    await screen.findByRole("row", { name: "Ana Gómez 5 7,0 1,6 0,6 2,4" }),
  ).toBeInTheDocument();
  for (const enlace of screen.getAllByRole("link", { name: "Ana Gómez" })) {
    expect(enlace).toHaveAttribute("href", "/jugadores/ver?id=1");
  }
  expect(screen.getByText("61", { selector: ".sr-only" })).toBeInTheDocument(); // el tablero gira, pero se lee el numero entero
  expect(screen.getByRole("link", { name: "Ver el partido" })).toHaveAttribute("href", "/partidos/ver?id=2");
});

it("los totales se ordenan por convertidos, desempatan por menos intentos y dejan afuera al que no sumo", async () => {
  mostrar(<Inicio />);
  const filas = (tabla: string) =>
    within(screen.getByRole("table", { name: tabla })).getAllByRole("row").slice(1).map((fila) => fila.textContent);
  await screen.findByRole("table", { name: "Goleadores" });
  expect(filas("Goleadores")).toEqual(["1Eva Paz1060", "2Ana Gómez535", "3Luz Rey103"]); // en promedio gana Ana
  expect(filas("Triples")).toEqual(["1Eva Paz205040%", "2Ana Gómez11100%", "3Luz Rey1911%"]);
  expect(filas("Dobles")).toEqual(["1Ana Gómez132065%"]);
});

it.each([
  ["con menos de 3 partidos no se entra a los promedios", 3, ["1Luz Rey"]],
  ["si nadie llego a 3, entran los que mas jugaron", 2, ["1Eva Paz", "2Luz Rey"]],
])("%s", async (_, partidosDeLuz, esperados) => {
  mostrar(<Inicio />, {
    "GET /api/clubes/7/lideres": {
      cuerpo: [lider(2, "Eva Paz", { puntos: 40 }), lider(3, "Luz Rey", { partidosJugados: partidosDeLuz, puntos: 3 })],
    },
  });
  const tabla = await screen.findByRole("table", { name: "Promedios por partido" });
  const nombres = within(tabla).getAllByRole("row").slice(1).map((fila) => within(fila).getAllByRole("cell")[0].textContent);
  expect(nombres).toEqual(esperados);
});

it("los graficos suman a todo el club, y sin lanzamientos dan 0 %", async () => {
  mostrar(<Inicio />, {
    "GET /api/clubes/7/lideres": {
      cuerpo: [
        lider(1, "Ana Gómez", { puntos: 20, t2c: 7, t2l: 10, t3c: 2, t3l: 10 }),
        lider(2, "Eva Paz", { puntos: 4, t2c: 2, t2l: 10 }),
      ],
    },
  });
  const barras = (grafico: string) =>
    within(screen.getByRole("list", { name: grafico })).getAllByRole("listitem").map((barra) => barra.textContent);
  await screen.findByRole("list", { name: "Porcentaje de tiro" });
  expect(barras("Porcentaje de tiro")).toEqual(["Dobles 9 de 20 45%", "Triples 2 de 10 20%", "Libres 0 de 0 0%"]);
  expect(barras("De dónde salen los puntos")).toEqual(["Dobles 18 de 24 75%", "Triples 6 de 24 25%", "Libres 0 de 24 0%"]);
});

it("Inicio resume como viene el club y lista los anteriores al ultimo, con el puntaje propio primero", async () => {
  const jugados = [
    partido(1), // 61-48 de local
    partido(2, { clubLocal: "Unión", clubVisitante: "Atenas", puntosLocal: 50, puntosVisitante: 57 }),
    partido(3, { puntosLocal: null, puntosVisitante: null }), // sin resultado: no cuenta ni corta la racha
    partido(4, { clubLocal: "Sur", clubVisitante: "Atenas", puntosLocal: 60, puntosVisitante: 50 }),
    partido(5, { puntosLocal: 40, puntosVisitante: 44 }),
  ];
  mostrar(<Inicio />, { "GET /api/partidos": { cuerpo: jugados }, "GET /api/partidos/5": { estado: 404 } });
  expect(await screen.findByLabelText("Resumen del club")).toHaveTextContent(
    "Racha2 perdidosGanados y perdidos2 - 2A favor por partido52,0En contra por partido50,5",
  );
  const anteriores = within(screen.getByRole("list", { name: "Partidos anteriores" })).getAllByRole("listitem");
  expect(anteriores.map((uno) => uno.textContent)).toEqual([
    "SUSur04/05/2026, visitante50 - 60Derrota −10",
    "UNUnión03/05/2026, local— - —",
    "UNUnión02/05/2026, visitante57 - 50Victoria +7",
    "UNUnión01/05/2026, local61 - 48Victoria +13",
  ]);
});

it("si fallan los cuartos, Inicio muestra igual el resultado", async () => {
  const falla = { estado: 503, cuerpo: { codigo: "error_persistencia", mensaje: "No se pudo leer." } };
  mostrar(<Inicio />, { "GET /api/partidos/2": falla });
  expect(await screen.findByRole("heading", { name: "Último partido: derrota por 13" })).toBeInTheDocument();
  expect(screen.queryByRole("list", { name: "Puntos por cuarto" })).not.toBeInTheDocument();
});

it("sin partidos, Inicio saluda e invita a cargar el primero", async () => {
  mostrar(<Inicio />, { "GET /api/partidos": { cuerpo: [] } });
  expect(await screen.findByRole("heading", { name: "Hola, Ana" })).toBeInTheDocument();
  expect(screen.getByText("Todavía no cargaste partidos de este club.")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Cargar partido" })).toHaveAttribute("href", "/partidos/cargar");
});

it("Inicio sin club invita a elegir uno, y no pide partidos", async () => {
  const pedidos = mostrar(<Inicio />, { "GET /api/sesion": { cuerpo: { ...SESION, club_activo: null } } });
  expect(await screen.findByRole("link", { name: "Elegir club" })).toHaveAttribute("href", "/clubes");
  expect(pedidos).toHaveLength(1);
});

it("el listado dice si el club gano y filtra sin volver a pedir", async () => {
  const pedidos = mostrar(<Partidos />);
  await screen.findByRole("heading", { name: "mayo de 2026" });
  // El mas nuevo arriba. El renglon entero es el link, y se lee completo
  expect(renglones()).toHaveLength(2);
  expect(renglones()[0]).toHaveAccessibleName(/2 .*Liga 2026 · U15 Unión 61 - 48 Atenas Derrota$/);
  expect(renglones()[1]).toHaveAccessibleName(/1 .*Apertura 2026 · U13 Atenas 61 - 48 Unión Victoria$/);
  expect(renglones()[1]).toHaveAttribute("href", "/partidos/ver?id=1");

  const antes = pedidos.length;
  await userEvent.selectOptions(screen.getByLabelText("Filtrar por categoría"), "U15");
  expect(renglones()).toHaveLength(1);
  await userEvent.selectOptions(screen.getByLabelText("Filtrar por competencia"), "Apertura (2026)");
  expect(screen.getByText("No hay partidos para mostrar con los filtros elegidos.")).toBeInTheDocument();
  expect(pedidos).toHaveLength(antes);
});

it("los partidos se agrupan por mes, del mas nuevo al mas viejo", async () => {
  const viejo = partido(1, { fecha: "2025-12-31" });
  mostrar(<Partidos />, { "GET /api/partidos": { cuerpo: [viejo, partido(2), partido(3)] } });
  await screen.findByRole("heading", { name: "mayo de 2026" });
  const meses = screen.getAllByRole("heading", { level: 2 }).map((titulo) => titulo.textContent);
  expect(meses).toEqual(["mayo de 2026", "diciembre de 2025"]);
  expect(screen.getAllByRole("list").map((lista) => lista.children.length)).toEqual([2, 1]);
});

it("las competencias son las del club elegido, y con todos los clubes no hay victoria ni derrota", async () => {
  const pedidos = mostrar(<Partidos />);
  await screen.findByRole("heading", { name: "mayo de 2026" });
  const opciones = () => within(screen.getByLabelText("Filtrar por competencia")).getAllByRole("option").length - 1;
  await waitFor(() => expect(opciones()).toBe(2));

  await userEvent.selectOptions(screen.getByLabelText("Club"), "Todos los clubes");
  await waitFor(() => expect(opciones()).toBe(3));
  await screen.findByRole("heading", { name: "mayo de 2026" });
  expect(screen.queryByText("Victoria")).not.toBeInTheDocument();
  const busquedas = pedidos.filter((p) => p.url.includes("/api/partidos")).map((p) => new URL(p.url).search);
  expect(busquedas).toEqual(["?idClub=7", ""]);
});

const boxscore = (cambio = {}) => ({
  idPartido: 1, idJugador: 1, idClub: 7, nombreJugador: "Ana Gómez", nombreClub: "Atenas", minutosJugados: 13.483333,
  puntos: 12, t2c: 6, t2l: 9, t3c: 0, t3l: 1, t1c: 0, t1l: 0, rebotesDef: 3, rebotesOf: 2, rebotesTotales: 5,
  asistencias: 4, recuperos: 0, perdidas: 0, taponesRecibidos: 0, taponesRealizados: 0, faltasRecibidas: 0,
  faltasCometidas: 0, dorsal: "00", titular: true, ...cambio,
}); // prettier-ignore
const DETALLE = {
  "GET /api/partidos/1": {
    cuerpo: {
      idPartido: 1, fecha: "2026-05-01", idCompetencia: 1, idCategoria: 1, idClubLocal: 7, idClubVisitante: 8,
      estadio: null, cuartos: [{ idClub: 7, nroCuarto: 1, puntos: 61 }, { idClub: 8, nroCuarto: 1, puntos: 48 }],
    }, // prettier-ignore
  },
  "GET /api/partidos/1/boxscore": { cuerpo: [boxscore()] },
  "GET /api/partidos/1/totales": {
    cuerpo: [
      { ...boxscore(), origen: "boxscore" },
      { ...boxscore({ idClub: 8, nombreClub: "Unión", puntos: 48 }), origen: "totales" },
    ],
  },
};

it("el detalle muestra cuartos, totales y el boxscore de quien lo tiene", async () => {
  mostrar(<VerPartido />, DETALLE);
  expect(await screen.findByRole("heading", { name: "Atenas vs Unión: Victoria por 13" })).toBeInTheDocument();
  expect(screen.getByRole("list", { name: "Puntos por cuarto" })).toHaveTextContent("Cuarto 1 61 - 48");
  expect(screen.getByRole("row", { name: /^Unión Totales cargados 48/ })).toBeInTheDocument();
  expect(screen.getByRole("row", { name: /^00 Ana Gómez\s*· titular 13:29 12 6\/9/ })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Boxscore Atenas" })).toBeInTheDocument();
  expect(screen.queryByRole("heading", { name: "Boxscore Unión" })).not.toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Editar partido" })).toHaveAttribute("href", "/partidos/editar?id=1");
});

it("los mejores salen de los dos equipos, cuentan los empates y saltean el rubro sin datos", async () => {
  const filas = [
    boxscore({ asistencias: 0 }),
    boxscore({ idJugador: 2, nombreJugador: "Eva Paz", puntos: 7, asistencias: 0 }),
    boxscore({ idJugador: 3, nombreJugador: "Luz Rey", idClub: 8, nombreClub: "Unión", puntos: 15, rebotesTotales: 1, asistencias: 0, valoracion: -2 }),
  ];
  mostrar(<VerPartido />, { ...DETALLE, "GET /api/partidos/1/boxscore": { cuerpo: filas } });
  const tarjetas = within(await screen.findByRole("list", { name: "Los mejores del partido" })).getAllByRole("listitem");
  expect(tarjetas.map((tarjeta) => tarjeta.textContent)).toEqual([
    "UNMás puntos, de UniónLuz Rey15",
    "ATMás rebotes, de AtenasAna Gómez y 1 más5",
    "UNMejor valoración, de UniónLuz Rey-2",
  ]);
  // (adelante van las letras del escudo). La columna VAL esta solo en el boxscore que la trae
  expect(screen.getAllByRole("columnheader", { name: "VAL" })).toHaveLength(1);
});

it("un partido de otros clubes no se puede editar", async () => {
  const ajeno = { ...DETALLE["GET /api/partidos/1"].cuerpo, idClubLocal: 8, idClubVisitante: 9 };
  mostrar(<VerPartido />, {
    ...DETALLE,
    "GET /api/partidos": { cuerpo: [{ ...AJENO, idPartido: 1 }] },
    "GET /api/partidos/1": { cuerpo: ajeno },
  });
  expect(await screen.findByRole("heading", { name: "Unión vs Sur" })).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: "Editar partido" })).not.toBeInTheDocument();
});

it.each(["id=99", "id=abc", ""])("con «%s» en la direccion avisa que no esta", async (busqueda) => {
  navegacion.busqueda = busqueda;
  const nada = { estado: 404, cuerpo: { codigo: "RecursoNoEncontradoError", mensaje: "No existe" } };
  mostrar(<VerPartido />, {
    "GET /api/partidos/99": nada,
    "GET /api/partidos/99/boxscore": { cuerpo: [] },
    "GET /api/partidos/99/totales": { cuerpo: [] },
  });
  expect(await screen.findByText(/No se encontró el partido/)).toBeInTheDocument();
});

it("eliminar pregunta antes y vuelve al listado", async () => {
  const pedidos = mostrar(<VerPartido />, { ...DETALLE, "DELETE /api/partidos/1": { estado: 204 } });
  await userEvent.click(await screen.findByRole("button", { name: "Eliminar partido" }));
  expect(pedidos.some((p) => p.method === "DELETE")).toBe(false);
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Eliminar" }));
  await waitFor(() => expect(navegacion.replace).toHaveBeenCalledWith("/partidos"));
});
