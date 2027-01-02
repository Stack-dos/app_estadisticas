import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import Jugadores from "@/app/(interna)/jugadores/page";
import { hoy } from "@/lib/texto";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const JUAN = { id: 1, nombre: "Juan", apellido: "Pérez", nombre_completo: "Juan Pérez", anioNacimiento: 2010 };
const EVA = { id: 2, nombre: "Eva", apellido: "Sosa", nombre_completo: "Eva Sosa", anioNacimiento: null };
const LIBRE = { id: 3, nombre_completo: "Leo Ruiz", anioNacimiento: 2011, club: null };
const BASE = {
  "GET /api/sesion": { cuerpo: SESION },
  "GET /api/clubes/7/jugadores": { cuerpo: [JUAN, EVA] },
  "GET /api/clubes/7/lideres": {
    cuerpo: [
      { idJugador: 1, partidosJugados: 2, minutos: 41, puntos: 15, rebotesOf: 1, rebotesDef: 4, asistencias: 3, ultimosPuntos: [5, 10] },
      // Ya no esta en el plantel: no sale en la tabla ni cambia la escala de las barras
      { idJugador: 9, partidosJugados: 1, minutos: 30, puntos: 40, rebotesOf: 0, rebotesDef: 0, asistencias: 0, ultimosPuntos: [40] },
    ],
  },
  "GET /api/jugadores": { cuerpo: [{ ...JUAN, club: "Atenas" }, { ...EVA, club: "Atenas" }, LIBRE] },
  "GET /api/jugadores/busqueda": { cuerpo: [] },
  "GET /api/jugadores/duplicados": { cuerpo: [] },
};

async function mostrar(extra: Parameters<typeof simularApi>[0] = {}) {
  const pedidos = simularApi({ ...BASE, ...extra });
  render(<Jugadores />, { wrapper: DatosNuevos });
  await screen.findByRole("button", { name: "Nuevo jugador" });
  return pedidos;
}
const nombres = () =>
  screen
    .getAllByRole("row")
    .slice(1)
    .map((fila) => fila.firstChild?.textContent);
const boton = (name: string) => screen.findByRole("button", { name });
const enviado = async (pedidos: Request[], metodo: string) => pedidos.find((p) => p.method === metodo)?.json();

describe("listas", () => {
  it.each([
    ["perez", ["Juan Pérez"]],
    ["  PÉREZ ju", ["Juan Pérez"]],
    ["", ["Juan Pérez", "Eva Sosa"]],
  ])("buscar «%s» no distingue tildes, mayusculas ni orden", async (busqueda, esperados) => {
    await mostrar();
    await screen.findByText("Eva Sosa");
    if (busqueda) await userEvent.type(screen.getByLabelText("Buscar jugador"), busqueda);
    expect(nombres()).toEqual(esperados);
  });

  it("si nadie coincide lo dice, distinto de no tener jugadores", async () => {
    await mostrar();
    await screen.findByText("Eva Sosa");
    await userEvent.type(screen.getByLabelText("Buscar jugador"), "zzz");
    expect(screen.getByText("No se encontraron jugadores con ese nombre.")).toBeInTheDocument();
  });

  it("el nombre lleva a la ficha, y se ve cuanto promedia", async () => {
    await mostrar();
    expect(await screen.findByRole("link", { name: "Juan Pérez" })).toHaveAttribute("href", "/jugadores/ver?id=1");
    const numeros = screen
      .getAllByRole("row")
      .slice(1)
      .map((fila) => within(fila).getAllByRole("cell").slice(2, 8).map((celda) => celda.textContent));
    expect(numeros).toEqual([
      ["2", "20:30", "7,5", "2,5", "1,5", "5, 10"],
      ["—", "—", "—", "—", "—", "—"],
    ]);
    const barras = screen.getByTitle("Puntos: 5, 10").querySelectorAll("[style]");
    expect([...barras].map((barra) => barra.getAttribute("style"))).toEqual(["height: 50%;", "height: 100%;"]);
  });

  it("un club sin jugadores dice como cargar el primero", async () => {
    await mostrar({ "GET /api/clubes/7/jugadores": { cuerpo: [] } });
    expect(await screen.findByText(/Cargá el primero/)).toBeInTheDocument();
  });

  it("en todos los clubes muestra el club y solo deja eliminar al que no tiene", async () => {
    await mostrar();
    await userEvent.click(screen.getByRole("radio", { name: "En todos los clubes" }));
    const libre = within((await screen.findByText("Leo Ruiz")).closest("tr")!);
    expect(libre.getByText("Sin club")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /^Eliminar a/ })).toHaveLength(1);
    expect(libre.getByRole("button", { name: "Eliminar a Leo Ruiz" })).toBeInTheDocument();
  });
});

describe("alta", () => {
  async function completar(anio = "2012") {
    await userEvent.click(await boton("Nuevo jugador"));
    await userEvent.type(screen.getByLabelText("Nombre"), " Leo ");
    await userEvent.type(screen.getByLabelText("Apellido"), "Ruiz");
    if (anio) await userEvent.type(screen.getByLabelText("Año de nacimiento (opcional)"), anio);
    await userEvent.click(await boton("Registrar jugador"));
  }

  it("registra al jugador con la fecha de hoy", async () => {
    const pedidos = await mostrar({ "POST /api/clubes/7/jugadores": { estado: 201, cuerpo: LIBRE } });
    await completar();
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(await enviado(pedidos, "POST")).toEqual({
      nombre: "Leo",
      apellido: "Ruiz",
      anioNacimiento: 2012,
      fechaDesde: hoy(),
    });
  });

  it("el año es opcional", async () => {
    const pedidos = await mostrar({ "POST /api/clubes/7/jugadores": { estado: 201, cuerpo: LIBRE } });
    await completar("");
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(await enviado(pedidos, "POST")).toMatchObject({ anioNacimiento: null });
  });

  it("un año que no es un numero no se manda", async () => {
    const pedidos = await mostrar();
    await completar("dos mil");
    expect(await screen.findByRole("alert")).toHaveTextContent("debe ser un número entero");
    expect(pedidos.every((p) => p.method === "GET")).toBe(true);
  });

  const CON_HOMONIMO = { "GET /api/jugadores/busqueda": { cuerpo: [LIBRE] } };

  it("si ya existe y no tiene club, lo suma en vez de duplicarlo", async () => {
    const pedidos = await mostrar({ ...CON_HOMONIMO, "POST /api/jugadores/3/vinculo": { estado: 201, cuerpo: {} } });
    await completar();
    await userEvent.click(await boton("Sumarlo a Atenas"));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(await enviado(pedidos, "POST")).toEqual({ idClub: 7, fechaDesde: hoy() });
  });

  it("si es otra persona, lo crea igual", async () => {
    const pedidos = await mostrar({
      ...CON_HOMONIMO,
      "POST /api/clubes/7/jugadores": { estado: 201, cuerpo: LIBRE },
    });
    await completar();
    await userEvent.click(await boton("Es otra persona: crearlo"));
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(await enviado(pedidos, "POST")).toMatchObject({ nombre: "Leo", apellido: "Ruiz" });
  });

  it("al volver conserva lo escrito, y al que tiene club no lo ofrece", async () => {
    await mostrar({
      "GET /api/jugadores/busqueda": { cuerpo: [JUAN] },
    });
    await completar();
    expect(await screen.findByText("¿Es la misma persona?", { exact: false })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /^Sumarlo/ })).not.toBeInTheDocument();
    await userEvent.click(await boton("Volver"));
    expect(screen.getByLabelText("Nombre")).toHaveValue("Leo");
    expect(screen.getByLabelText("Año de nacimiento (opcional)")).toHaveValue("2012");
  });
});

it("edita a un jugador, y puede quedar sin año", async () => {
  const pedidos = await mostrar({ "PUT /api/jugadores/1": { cuerpo: JUAN } });
  await userEvent.click(await boton("Editar a Juan Pérez"));
  expect(screen.getByLabelText("Apellido")).toHaveValue("Pérez");
  await userEvent.clear(screen.getByLabelText("Año de nacimiento (opcional)"));
  await userEvent.click(await boton("Guardar"));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  expect(await enviado(pedidos, "PUT")).toEqual({ nombre: "Juan", apellido: "Pérez", anioNacimiento: null });
});

it("da de baja con fecha y vuelve a pedir el plantel", async () => {
  const pedidos = await mostrar({ "POST /api/jugadores/1/vinculo/cierre": { cuerpo: {} } });
  await userEvent.click(await boton("Dar de baja a Juan Pérez"));
  await userEvent.click(await boton("Dar de baja"));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
  expect(await enviado(pedidos, "POST")).toEqual({ fechaHasta: hoy() });
  expect(pedidos.filter((p) => p.url.endsWith("/clubes/7/jugadores"))).toHaveLength(2);
});

it("si el jugador tiene partidos no se elimina y dice por que", async () => {
  await mostrar({
    "DELETE /api/jugadores/1": { estado: 409, cuerpo: { codigo: "JugadorEnUsoError", mensaje: "Tiene partidos." } },
  });
  await userEvent.click(await boton("Eliminar a Juan Pérez"));
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Eliminar" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Tiene partidos.");
});

describe("fusionar", () => {
  const OTRO_JUAN = { id: 4, nombre_completo: "JUAN PEREZ", anioNacimiento: null, club: "Pesca" };
  const PREVIA = { partidos: 3, vinculos: 1, listas: 0, partidos_en_comun: [], club_que_deja: "Pesca" };
  const CON_DUPLICADOS = {
    "GET /api/jugadores/duplicados": { cuerpo: [{ uno: { ...JUAN, club: "Atenas" }, otro: OTRO_JUAN }] },
    "GET /api/jugadores/1/fusion": { cuerpo: PREVIA },
    "GET /api/jugadores/4/fusion": { cuerpo: { ...PREVIA, partidos: 9, club_que_deja: "Atenas" } },
  };
  const verTodos = () => userEvent.click(screen.getByRole("radio", { name: "En todos los clubes" }));
  const confirmar = () => within(screen.getByRole("dialog")).getByRole("button", { name: "Fusionar" });

  it("sin duplicados no muestra la seccion", async () => {
    await mostrar();
    await verTodos();
    await screen.findByText("Leo Ruiz");
    expect(screen.queryByText(/Posibles duplicados/)).not.toBeInTheDocument();
  });

  it("en «Del club» avisa de los suyos y no de los de otros clubes", async () => {
    const ajeno = { ...OTRO_JUAN, id: 8, nombre_completo: "ANA DIAZ" };
    const pedidos = await mostrar({
      "GET /api/jugadores/duplicados": {
        cuerpo: [
          { uno: { ...JUAN, club: "Atenas" }, otro: OTRO_JUAN },
          { uno: ajeno, otro: { ...ajeno, id: 9, club: "Banco" } },
        ],
      },
      "GET /api/jugadores/1/fusion": { cuerpo: PREVIA },
      "GET /api/jugadores/4/fusion": { cuerpo: PREVIA },
      "POST /api/jugadores/1/fusion": { cuerpo: JUAN },
    });
    await userEvent.click(await screen.findByText("Posibles duplicados (1)"));
    expect(screen.queryByText("ANA DIAZ")).not.toBeInTheDocument();
    await userEvent.click(await boton("Fusionar los dos Juan Pérez"));
    await screen.findByText(/pasan 3 partidos/);
    await userEvent.click(confirmar());
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(pedidos.filter((p) => p.url.endsWith("/lideres"))).toHaveLength(2); // los numeros de la tabla cambian
  });

  it("desde un duplicado muestra que se mueve, y lo fusiona", async () => {
    const pedidos = await mostrar({ ...CON_DUPLICADOS, "POST /api/jugadores/1/fusion": { cuerpo: JUAN } });
    await verTodos();
    await userEvent.click(await screen.findByText(/Posibles duplicados/));
    await userEvent.click(await boton("Fusionar los dos Juan Pérez"));
    expect(await screen.findByText(/pasan 3 partidos, 1 vínculo con clubes y 0 listas/)).toBeInTheDocument();
    expect(screen.getByText(/queda en Atenas y su paso por Pesca se cierra/)).toBeInTheDocument();
    await userEvent.click(confirmar());
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(await enviado(pedidos, "POST")).toEqual({ idAbsorbido: 4 });
    expect(pedidos.filter((p) => p.url.endsWith("/duplicados"))).toHaveLength(2);
  });

  it("arranca en el que mas partidos tiene, y se puede elegir el otro", async () => {
    const pedidos = await mostrar({
      ...CON_DUPLICADOS,
      "GET /api/jugadores/1/fusion": { cuerpo: { ...PREVIA, partidos: 30 } }, // los de JUAN PEREZ
      "GET /api/jugadores/4/fusion": { cuerpo: { ...PREVIA, partidos: 1, club_que_deja: "Atenas" } },
      "POST /api/jugadores/1/fusion": { cuerpo: JUAN },
    });
    await verTodos();
    await userEvent.click(await screen.findByText(/Posibles duplicados/));
    await userEvent.click(await boton("Fusionar los dos Juan Pérez"));
    expect(await screen.findByRole("radio", { name: /JUAN PEREZ.*Pesca · 30 partidos$/ })).toBeChecked();
    expect(screen.getByText(/pasan 1 partido, .* listas/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("radio", { name: /Juan Pérez.*Atenas · 1 partido$/ }));
    expect(screen.getByText(/pasan 30 partidos/)).toBeInTheDocument();
    await userEvent.click(confirmar());
    await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
    expect(await enviado(pedidos, "POST")).toEqual({ idAbsorbido: 4 });
  });

  it("si jugaron el mismo partido dice cual y no deja, quede el que quede", async () => {
    const partidos_en_comun = ["2026-05-10: Atenas vs Pesca"];
    await mostrar({
      ...CON_DUPLICADOS,
      "GET /api/jugadores/1/fusion": { cuerpo: { ...PREVIA, partidos_en_comun } },
      "GET /api/jugadores/4/fusion": { cuerpo: { ...PREVIA, partidos_en_comun } },
    });
    await verTodos();
    await userEvent.click(await screen.findByText(/Posibles duplicados/));
    await userEvent.click(await boton("Fusionar los dos Juan Pérez"));
    expect(await screen.findByText("2026-05-10: Atenas vs Pesca")).toBeInTheDocument();
    expect(confirmar()).toBeDisabled();
    await userEvent.click(screen.getByRole("radio", { name: /JUAN PEREZ/ }));
    expect(confirmar()).toBeDisabled();
  });

  it("uno mal escrito se busca a mano", async () => {
    const previa = { cuerpo: { ...PREVIA, club_que_deja: null } };
    await mostrar({ "GET /api/jugadores/3/fusion": previa, "GET /api/jugadores/2/fusion": previa });
    await verTodos();
    await userEvent.click(await boton("Fusionar a Leo Ruiz con otro"));
    const dialogo = within(screen.getByRole("dialog"));
    await userEvent.type(dialogo.getByLabelText("Buscar al otro jugador"), "leo");
    expect(dialogo.getByText("No se encontraron otros jugadores con ese nombre.")).toBeInTheDocument();
    await userEvent.clear(dialogo.getByLabelText("Buscar al otro jugador"));
    await userEvent.type(dialogo.getByLabelText("Buscar al otro jugador"), "sosa");
    await userEvent.click(dialogo.getByRole("button", { name: /Eva Sosa/ }));
    expect(await screen.findByText(/pasan 3 partidos/)).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: /Leo Ruiz/ })).toBeChecked(); // con los mismos partidos queda el de la fila
  });
});
