import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";

import Inscripciones from "@/app/(interna)/inscripciones/page";
import { hoy } from "@/lib/texto";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

vi.mock("next/navigation", () => ({ usePathname: () => "/inscripciones/" }));

const U13 = { idCategoria: 1, nombre: "U13" };
const U15 = { idCategoria: 2, nombre: "U15" };
const APERTURA = {
  idCompetencia: 1,
  nombre: "Apertura",
  anio: 2026,
  tipo: null,
};
const CLAUSURA = {
  idCompetencia: 2,
  nombre: "Clausura",
  anio: 2025,
  tipo: null,
};
const INSCRIPCION = {
  idInscripcion: 1,
  idClub: 7,
  idCategoria: 1,
  idCompetencia: 1,
  idListaBuenaFe: 10,
};
const JUAN = {
  id: 1,
  nombre: "Juan",
  apellido: "Pérez",
  nombre_completo: "Juan Pérez",
  anioNacimiento: 2010,
};
const EVA = {
  id: 2,
  nombre: "Eva",
  apellido: "Sosa",
  nombre_completo: "Eva Sosa",
  anioNacimiento: null,
};

const BASE = {
  "GET /api/sesion": { cuerpo: SESION },
  "GET /api/clubes/7/inscripciones": { cuerpo: [INSCRIPCION] },
  "GET /api/competencias": { cuerpo: [APERTURA, CLAUSURA] },
  "GET /api/competencias/1/categorias": { cuerpo: [U13] },
  "GET /api/competencias/2/categorias": { cuerpo: [U15] },
  "GET /api/categorias": { cuerpo: [U13, U15] },
  "GET /api/inscripciones/1/jugadores": { cuerpo: [JUAN, EVA] },
  "GET /api/clubes/7/jugadores": { cuerpo: [JUAN, EVA] },
};

function mostrar(extra: Parameters<typeof simularApi>[0] = {}) {
  const pedidos = simularApi({ ...BASE, ...extra });
  render(<Inscripciones />, { wrapper: DatosNuevos });
  return pedidos;
}

const tabla = () => screen.findByRole("table", { name: "Inscripciones del club" });

async function elegirInscripcion(competencia: string, categoria: string) {
  await userEvent.selectOptions(screen.getByLabelText("Competencia"), competencia);
  await userEvent.selectOptions(screen.getByLabelText("Categoría"), categoria);
}

it("muestra cada inscripcion con su competencia, categoria y jugadores en la lista", async () => {
  mostrar();
  const pantalla = within(await tabla());
  expect(pantalla.getByText("Apertura")).toBeInTheDocument();
  expect(pantalla.getByText("2026")).toBeInTheDocument();
  expect(pantalla.getByText("U13")).toBeInTheDocument();
  expect(await pantalla.findByRole("cell", { name: "2" })).toBeInTheDocument();
});

it("ofrece solo las categorias de la competencia elegida", async () => {
  mostrar();
  await tabla();
  await userEvent.selectOptions(screen.getByLabelText("Competencia"), "Clausura (2025)");
  const opciones = within(screen.getByLabelText("Categoría")).getAllByRole("option");
  expect(opciones.map((opcion) => opcion.textContent)).toEqual(["Elegí una categoría", "U15"]);
});

it("inscribe al club con los datos elegidos y lo confirma", async () => {
  const pedidos = mostrar({
    "POST /api/inscripciones": {
      estado: 201,
      cuerpo: { ...INSCRIPCION, idInscripcion: 2 },
    },
  });
  await tabla();
  await elegirInscripcion("Apertura (2026)", "U13");
  await userEvent.click(screen.getByRole("button", { name: "Inscribir club" }));
  expect(await screen.findByRole("status")).toHaveTextContent("Club inscripto.");
  expect(await pedidos.find((p) => p.method === "POST")!.json()).toEqual({
    idClub: 7,
    idCompetencia: 1,
    idCategoria: 1,
    fechaPresentacion: hoy(),
  });
  expect(screen.getByLabelText("Competencia")).toHaveValue("");
});

it("con el plantel marcado suma los jugadores a la lista nueva", async () => {
  const pedidos = mostrar({
    "POST /api/inscripciones": {
      estado: 201,
      cuerpo: { ...INSCRIPCION, idInscripcion: 2 },
    },
    "POST /api/inscripciones/2/jugadores": {
      cuerpo: { agregados: [1, 2], rechazados: [] },
    },
  });
  await tabla();
  await userEvent.click(
    screen.getByRole("checkbox", {
      name: "Agregar todo el plantel a la lista",
    }),
  );
  await elegirInscripcion("Apertura (2026)", "U13");
  await userEvent.click(screen.getByRole("button", { name: "Inscribir club" }));
  expect(await screen.findByRole("status")).toHaveTextContent("Club inscripto. Se agregaron 2 jugadores a la lista.");
  const [, agregar] = pedidos.filter((p) => p.method === "POST");
  expect(await agregar.json()).toEqual({ idJugadores: [1, 2] });
});

it("si el plantel no se puede sumar, la inscripcion queda hecha y se avisa sin decir que fallo", async () => {
  mostrar({
    "POST /api/inscripciones": {
      estado: 201,
      cuerpo: { ...INSCRIPCION, idInscripcion: 2 },
    },
    "POST /api/inscripciones/2/jugadores": {
      estado: 503,
      cuerpo: { codigo: "sin_servicio", mensaje: "Caído" },
    },
  });
  await tabla();
  await userEvent.click(
    screen.getByRole("checkbox", {
      name: "Agregar todo el plantel a la lista",
    }),
  );
  await elegirInscripcion("Apertura (2026)", "U13");
  await userEvent.click(screen.getByRole("button", { name: "Inscribir club" }));
  expect(await screen.findByRole("status")).toHaveTextContent(
    "Club inscripto, pero no se pudo sumar el plantel: hacelo en Listas de buena fe.",
  );
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
});

it("sin competencia elegida muestra el error y no manda nada", async () => {
  const pedidos = mostrar();
  await tabla();
  await userEvent.click(screen.getByRole("button", { name: "Inscribir club" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Elegí una competencia.");
  expect(pedidos.some((p) => p.method === "POST")).toBe(false);
});

it("si la baja falla con 409, el dialogo queda abierto con el motivo", async () => {
  mostrar({
    "DELETE /api/inscripciones/1": {
      estado: 409,
      cuerpo: {
        codigo: "InscripcionConPartidosError",
        mensaje: "Ya jugó partidos.",
      },
    },
  });
  await userEvent.click(
    await screen.findByRole("button", {
      name: "Dar de baja de Apertura (2026) U13",
    }),
  );
  await userEvent.click(
    within(screen.getByRole("dialog")).getByRole("button", {
      name: "Dar de baja",
    }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent("Ya jugó partidos.");
  expect(screen.getByRole("dialog")).toBeInTheDocument();
});

it("filtra la tabla por año de la competencia", async () => {
  mostrar({
    "GET /api/clubes/7/inscripciones": {
      cuerpo: [INSCRIPCION, { ...INSCRIPCION, idInscripcion: 3, idCompetencia: 2, idCategoria: 2 }],
    },
    "GET /api/inscripciones/3/jugadores": { cuerpo: [] },
  });
  await tabla();
  await userEvent.selectOptions(screen.getByLabelText("Filtrar por año"), "2025");
  const visibles = within(screen.getByRole("table", { name: "Inscripciones del club" }));
  expect(visibles.getByText("Clausura")).toBeInTheDocument();
  expect(visibles.queryByText("Apertura")).not.toBeInTheDocument();
});

it("sin inscripciones dice como inscribirse", async () => {
  mostrar({ "GET /api/clubes/7/inscripciones": { cuerpo: [] } });
  expect(await screen.findByText(/Inscribilo con el formulario/)).toBeInTheDocument();
});
