import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";

import CargarPartido from "@/app/(interna)/partidos/cargar/page";
import EditarPartido from "@/app/(interna)/partidos/editar/page";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const navegacion = vi.hoisted(() => ({ push: vi.fn() }));
vi.mock("next/navigation", () => ({
  useRouter: () => navegacion,
  useSearchParams: () => new URLSearchParams("id=1"),
}));
beforeEach(() => navegacion.push.mockReset());

const jugador = (id: number, nombre_completo: string) => {
  const [nombre, apellido] = nombre_completo.split(" ");
  return { id, nombre, apellido, nombre_completo, anioNacimiento: null };
};
const LISTA = [jugador(1, "Ana Gómez"), jugador(2, "Bea Ruiz")];
const INSCRIPCION = { idInscripcion: 1, idClub: 7, idCompetencia: 1, idCategoria: 1, idListaBuenaFe: 1 };

const BASE = {
  "GET /api/sesion": { cuerpo: SESION },
  "GET /api/clubes": {
    cuerpo: [
      { idClub: 7, nombre: "Atenas" },
      { idClub: 8, nombre: "Unión" },
    ],
  },
  "GET /api/competencias": { cuerpo: [{ idCompetencia: 1, nombre: "Apertura", anio: 2026, tipo: null }] },
  "GET /api/competencias/1/categorias": { cuerpo: [] },
  "GET /api/categorias": { cuerpo: [{ idCategoria: 1, nombre: "U13" }] },
  "GET /api/clubes/7/inscripciones": { cuerpo: [INSCRIPCION] },
  "GET /api/clubes/8/inscripciones": { cuerpo: [{ ...INSCRIPCION, idInscripcion: 2, idClub: 8 }] },
  "GET /api/inscripciones/1/jugadores": { cuerpo: LISTA },
  "GET /api/inscripciones/2/jugadores": { cuerpo: [jugador(20, "Eva Sosa")] },
  "GET /api/partidos": { cuerpo: [] },
  "POST /api/partidos": { estado: 201, cuerpo: {} },
  "PUT /api/partidos/1": { cuerpo: {} },
};
type Respuestas = Parameters<typeof simularApi>[0];

const mostrar = (pantalla: React.ReactElement, extra: Respuestas = {}) => {
  const pedidos = simularApi({ ...BASE, ...extra });
  render(pantalla, { wrapper: DatosNuevos });
  return pedidos;
};
const siguiente = async () => {
  const boton = screen.getByRole("button", { name: "Siguiente" });
  await waitFor(() => expect(boton).toBeEnabled());
  await userEvent.click(boton);
};
const escribir = async (celda: string, texto: string) => {
  const entrada = screen.getByLabelText(celda);
  await userEvent.clear(entrada);
  if (texto) await userEvent.type(entrada, texto);
};
async function irALaPlanilla(rival = "Unión", extra: Respuestas = {}) {
  const pedidos = mostrar(<CargarPartido />, extra);
  await userEvent.type(await screen.findByLabelText("Rival"), rival);
  await siguiente();
  await screen.findByRole("heading", { name: "Tu equipo: Atenas" });
  return pedidos;
}
const enviado = (pedidos: Request[], metodo = "POST") => pedidos.find((p) => p.method === metodo)!.json();

it("sin inscripciones manda a inscribirse", async () => {
  mostrar(<CargarPartido />, { "GET /api/clubes/7/inscripciones": { cuerpo: [] } });
  expect(await screen.findByRole("link", { name: "Ir a Inscripciones" })).toBeInTheDocument();
});

it("no avanza sin rival, ni con el propio club de rival", async () => {
  mostrar(<CargarPartido />);
  await screen.findByLabelText("Rival");
  await siguiente();
  expect(screen.getByRole("alert")).toHaveTextContent("Elegí el rival o escribí su nombre.");
  await userEvent.type(screen.getByLabelText("Rival"), "ATENAS");
  await siguiente();
  expect(screen.getByRole("alert")).toHaveTextContent("El rival no puede ser tu propio club.");
});

it("carga completa contra un rival nuevo, con solo el resultado y los cuartos", async () => {
  const pedidos = await irALaPlanilla("Molino Viejo");
  await escribir("Ana Gómez, T2C", "3");
  await escribir("Ana Gómez, T2L", "5");
  await escribir("Ana Gómez, dorsal", "00");
  await userEvent.click(screen.getByLabelText("Ana Gómez, titular"));
  await escribir("Bea Ruiz, AST", "2");
  await escribir("Molino Viejo, PTS", "4");
  await escribir("Atenas, Q1", "6");
  await escribir("Molino Viejo, Q1", "4");
  expect(screen.getByRole("status", { name: "Marcador" })).toHaveTextContent("Atenas 6 - 4 Molino Viejo");

  await siguiente();
  expect(screen.getByText(/«Molino Viejo» no existe todavía/)).toBeInTheDocument();
  expect(screen.getByText(/Cargaste 2 jugadores de tu equipo/)).toBeInTheDocument();
  expect(pedidos.some((p) => p.method === "POST")).toBe(false);
  await userEvent.click(screen.getByRole("button", { name: "Guardar partido" }));

  await waitFor(() => expect(navegacion.push).toHaveBeenCalledWith("/partidos"));
  expect(await enviado(pedidos)).toMatchObject({
    partido: {
      idClubLocal: 7,
      idClubVisitante: 0,
      cuartos: [
        { idClub: 7, nroCuarto: 1, puntos: 6 },
        { idClub: 0, nroCuarto: 1, puntos: 4 },
      ],
    },
    boxscore_propio: {
      idClub: 7,
      estadisticas: [
        { idJugador: 1, puntos: 6, t2c: 3, t2l: 5, dorsal: "00", titular: true },
        { idJugador: 2, puntos: 0, asistencias: 2, dorsal: null, titular: false },
      ],
    },
    rival_totales: { idClub: 0, puntos: 4 },
    nombre_rival_nuevo: "Molino Viejo",
  });
});

it("marca la celda y el jugador del error, y le lleva el foco", async () => {
  await irALaPlanilla();
  await escribir("Bea Ruiz, T3C", "4");
  await escribir("Bea Ruiz, T3L", "2");
  await escribir("Unión, PTS", "50");
  const celda = screen.getByLabelText("Bea Ruiz, T3C");
  expect(celda).not.toHaveAttribute("aria-invalid"); // todavia esta escribiendo

  await siguiente();
  expect(celda).toHaveAttribute("aria-invalid", "true");
  expect(celda).toHaveFocus();
  expect(screen.getByText("Bea Ruiz: T3C (4) es mayor que T3L (2)")).toBeInTheDocument();

  await escribir("Bea Ruiz, T3L", "5");
  expect(celda).not.toHaveAttribute("aria-invalid");
});

it("se maneja con el teclado como un Excel", async () => {
  await irALaPlanilla();
  const celda = (nombre: string) => screen.getByLabelText(nombre);
  await userEvent.click(celda("Ana Gómez, T2C"));
  await userEvent.keyboard("3{Enter}");
  expect(celda("Bea Ruiz, T2C")).toHaveFocus();
  await userEvent.keyboard("1{ArrowRight}2{ArrowUp}");
  expect(celda("Ana Gómez, T2L")).toHaveFocus();
  await userEvent.keyboard("4{Tab}");
  expect(celda("Ana Gómez, T3C")).toHaveFocus();
  await userEvent.keyboard("{Shift>}{Enter}{/Shift}{ArrowLeft}{ArrowLeft}7");
  expect(celda("Ana Gómez, T2C")).toHaveValue("7"); // al llegar queda seleccionada: reemplaza
  expect(celda("Bea Ruiz, T2L")).toHaveValue("2");
});

it("Atrás y volver no pierde lo cargado, y cambiar de condicion no mezcla los puntos", async () => {
  await irALaPlanilla();
  await escribir("Ana Gómez, AST", "5");
  await escribir("Unión, PTS", "48");
  await escribir("Unión, Q1", "48");
  await userEvent.click(screen.getByRole("button", { name: "Atrás" }));
  await userEvent.click(screen.getByRole("radio", { name: "Visitante" }));
  await siguiente();
  expect(screen.getByLabelText("Ana Gómez, AST")).toHaveValue("5");
  expect(screen.getByLabelText("Unión, Q1")).toHaveValue("48");
  expect(screen.getByRole("status", { name: "Marcador" })).toHaveTextContent("Unión 48 - 0 Atenas");
});

it("el boxscore del rival trae su lista y suma jugadores a mano", async () => {
  const pedidos = await irALaPlanilla();
  await escribir("Ana Gómez, T1C", "1");
  await escribir("Ana Gómez, T1L", "1");
  await userEvent.click(screen.getByRole("radio", { name: "Boxscore por jugador" }));
  expect(await screen.findByLabelText("Eva Sosa, T2C")).toBeInTheDocument();
  expect(screen.queryByLabelText("Rival 1, nombre")).not.toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Agregar jugador" }));
  await escribir("Rival 1, nombre", "Mia");
  await userEvent.tab();
  await userEvent.keyboard("Paz");
  await escribir("Mia Paz, T2C", "1");
  await escribir("Mia Paz, T2L", "1");
  await siguiente();
  await userEvent.click(screen.getByRole("button", { name: "Guardar partido" }));
  await waitFor(() => expect(navegacion.push).toHaveBeenCalled());
  const cuerpo = await enviado(pedidos);
  expect(cuerpo.rival_boxscore).toMatchObject({
    idClub: 8,
    estadisticas: [{ idJugador: null, nombre: "Mia", apellido: "Paz", puntos: 2 }],
  });
  expect(cuerpo).not.toHaveProperty("rival_totales");
  expect(cuerpo.nombre_rival_nuevo).toBeNull();
});

it("no hay empates", async () => {
  await irALaPlanilla();
  await escribir("Ana Gómez, AST", "1");
  await escribir("Unión, PTS", "0");
  await siguiente();
  expect(screen.getByRole("alert")).toHaveTextContent("En básquet no hay empates");
});

it("con mas de 12 en la lista hay que elegir, y no deja pasar de 12", async () => {
  const lista = Array.from({ length: 13 }, (_, i) => jugador(i + 1, `Jugadora ${"ABCDEFGHIJKLM"[i]}`));
  await irALaPlanilla("Unión", { "GET /api/inscripciones/1/jugadores": { cuerpo: lista } });
  expect(screen.getByText("Convocados: 0/12")).toBeInTheDocument();
  expect(screen.getByText("Marcá a los convocados para armar la planilla.")).toBeInTheDocument();
  expect(screen.queryByRole("table", { name: "Planilla de Atenas" })).not.toBeInTheDocument();
  for (const { nombre_completo } of lista.slice(0, 12)) {
    await userEvent.click(screen.getByRole("checkbox", { name: nombre_completo }));
  }
  expect(screen.getByText("Convocados: 12/12")).toBeInTheDocument();
  expect(screen.getByRole("table", { name: "Planilla de Atenas" })).toBeInTheDocument();
  expect(screen.getByRole("checkbox", { name: "Jugadora M" })).toBeDisabled();
});

it("avisa si ya hay un partido igual", async () => {
  const hoy = new Date();
  const fecha = [hoy.getFullYear(), hoy.getMonth() + 1, hoy.getDate()].map((n) => String(n).padStart(2, "0")).join("-");
  await irALaPlanilla("Unión", {
    "GET /api/partidos": {
      cuerpo: [{ idPartido: 5, fecha, estadio: null, competencia: "Apertura", anioCompetencia: 2026, categoria: "U13", clubLocal: "Unión", clubVisitante: "Atenas" }],
    },
  });
  await escribir("Ana Gómez, AST", "1");
  await escribir("Unión, PTS", "9");
  await siguiente();
  expect(screen.getByText(/Ya cargaste un partido contra Unión/)).toBeInTheDocument();
});

it("si falla al guardar, muestra el motivo y se puede volver a corregir", async () => {
  await irALaPlanilla("Unión", {
    "POST /api/partidos": { estado: 422, cuerpo: { codigo: "DatoInvalidoError", mensaje: "No se pudo por algo" } },
  });
  await escribir("Ana Gómez, AST", "1");
  await escribir("Unión, PTS", "9");
  await siguiente();
  await userEvent.click(screen.getByRole("button", { name: "Guardar partido" }));
  expect(await screen.findByText("No se pudo por algo")).toBeInTheDocument();
  expect(navegacion.push).not.toHaveBeenCalled();
  await userEvent.click(screen.getByRole("button", { name: "Atrás" }));
  expect(screen.getByLabelText("Ana Gómez, AST")).toHaveValue("1");
});

const fila = (idJugador: number, nombreJugador: string, idClub: number, cambio = {}) => ({
  idPartido: 1, idJugador, idClub, nombreJugador, nombreClub: "", minutosJugados: 12.5, puntos: 4, t2c: 2, t2l: 3, t3c: 0,
  t3l: 0, t1c: 0, t1l: 0, rebotesDef: 0, rebotesOf: 0, rebotesTotales: 0, asistencias: 0, recuperos: 0, perdidas: 0,
  taponesRecibidos: 0, taponesRealizados: 0, faltasRecibidas: 0, faltasCometidas: 0, dorsal: "4", titular: null, ...cambio,
}); // prettier-ignore
const EDITADO = {
  "GET /api/partidos/1": {
    cuerpo: {
      idPartido: 1, fecha: "2026-05-01", idCompetencia: 1, idCategoria: 1, idClubLocal: 8, idClubVisitante: 7,
      estadio: "Club", cuartos: [{ idClub: 8, nroCuarto: 1, puntos: 9 }, { idClub: 7, nroCuarto: 1, puntos: 4 }],
    }, // prettier-ignore
  },
  "GET /api/partidos/1/boxscore": { cuerpo: [fila(1, "Ana Gómez", 7), fila(99, "Zoe Vieja", 7)] },
  "GET /api/partidos/1/totales": { cuerpo: [{ ...fila(0, "", 8, { puntos: 9, t2c: 0, t2l: 0 }), origen: "totales" }] },
};

it("editar arranca con lo guardado, avisa a quien se pierde y reemplaza el partido", async () => {
  const pedidos = mostrar(<EditarPartido />, EDITADO);
  expect(await screen.findByLabelText("Rival")).toHaveValue("Unión");
  expect(screen.getByLabelText("Fecha")).toHaveValue("2026-05-01");
  expect(screen.getByRole("radio", { name: "Visitante" })).toBeChecked();
  expect(await screen.findByText(/Zoe Vieja\. Si guardás, sus estadísticas se pierden/)).toBeInTheDocument();
  await siguiente();
  expect(screen.getByLabelText("Ana Gómez, Min")).toHaveValue("12:30");
  expect(screen.getByLabelText("Unión, PTS")).toHaveValue("9");
  expect(screen.queryByLabelText("Bea Ruiz, Min")).not.toBeInTheDocument(); // no estaba convocada

  await escribir("Ana Gómez, dorsal", "");
  await siguiente();
  expect(screen.getByText(/el dorsal se puede cambiar, pero no borrar \(era 4\)/)).toBeInTheDocument();
  await escribir("Ana Gómez, dorsal", "5");
  await siguiente();
  await userEvent.click(screen.getByRole("button", { name: "Guardar cambios" }));
  await waitFor(() => expect(navegacion.push).toHaveBeenCalled());
  const cuerpo = await enviado(pedidos, "PUT");
  expect(cuerpo.partido).toMatchObject({ idClubLocal: 8, idClubVisitante: 7, estadio: "Club" });
  expect(cuerpo.boxscore_propio.estadisticas).toEqual([
    expect.objectContaining({ idJugador: 1, dorsal: "5", titular: null, minutosJugados: 12.5 }),
  ]);
});

it("un partido de otros clubes no se edita", async () => {
  const cuerpo = { ...EDITADO["GET /api/partidos/1"].cuerpo, idClubVisitante: 9 };
  mostrar(<EditarPartido />, { ...EDITADO, "GET /api/partidos/1": { cuerpo } });
  expect(await screen.findByText("Ese partido no es de tu club.")).toBeInTheDocument();
});
