import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";

import ImportarPlanillas from "@/app/(interna)/partidos/importar/page";

import { DatosNuevos } from "./api-falsa";

beforeEach(() => {
  vi.stubGlobal("scrollTo", vi.fn());
  vi.stubGlobal("FormData", FormularioDePrueba);
});

/** jsdom no sabe mandar sus propios archivos: alcanza con recordar el nombre. */
class FormularioDePrueba {
  nombre = "";
  append(_: string, archivo: File) {
    this.nombre = archivo.name;
  }
  toString() {
    return this.nombre;
  }
}

const CERO = {
  minutos: 0, t2c: 0, t2l: 0, t3c: 0, t3l: 0, t1c: 0, t1l: 0, rebotesDef: 0, rebotesOf: 0, asistencias: 0, recuperos: 0,
  perdidas: 0, taponesRealizados: 0, taponesRecibidos: 0, faltasCometidas: 0, faltasRecibidas: 0,
}; // prettier-ignore
const equipo = (club: string, puntos: number) => ({
  club,
  jugadores: [{ ...CERO, nombre: `GOMEZ, ${club}`, puntos, dorsal: "4" }],
  totales: { ...CERO, nombre: "TOTALES", puntos },
});
const planilla = (local: string) => ({
  local: equipo(local, 60),
  visitante: equipo("Sur", 50),
  categoria: "U15",
  ciudad: "",
  competencia: "Liga",
  temporada: "",
  organizador: "",
  anio: "2026",
});
const DIFERENCIA = { equipo: "Malo", columna: "puntos", suma: 58, total: 60 };
const lado = (nombre_club: string, cambio = {}) => ({
  nombre_club, id_club: 1, id_competencia: 2, id_categoria: 2, creara_club: false, habilitara_categoria: false,
  creara_inscripcion: false, nuevos: [], existentes: [], ambiguos: [], ausentes_en_archivo: [], repetidos: [], ...cambio,
}); // prettier-ignore
const ANA = { id: 9, nombre: "Ana", apellido: "Gómez", nombre_completo: "Ana Gómez", anioNacimiento: 2012 };
const AMBIGUO = {
  indice: 0, nombre: "Ana", apellido: "Gomez", nombre_original: "GOMEZ, ANA",
  candidatos: [{ jugador: ANA, tiene_vinculo_vigente: true, ya_en_lista: false }],
}; // prettier-ignore

interface Opciones {
  ambiguos?: string[];
  repetidas?: (number | null)[];
  /** El error al confirmar el partido de ese local. */
  rechaza?: Record<string, { codigo: string; mensaje: string }>;
}

/** Una API con memoria minima: contesta segun el partido, no solo segun la ruta. */
function simular({ ambiguos = [], repetidas = [], rechaza = {} }: Opciones = {}) {
  const pedidos: { ruta: string; cuerpo: unknown }[] = [];
  vi.spyOn(globalThis, "fetch").mockImplementation(async (entrada) => {
    const pedido = entrada as Request;
    const ruta = new URL(pedido.url).pathname.replace("/api/", "");
    const texto = await pedido.text();
    const contestar = (cuerpo: unknown, status = 200) => new Response(JSON.stringify(cuerpo), { status });
    if (ruta === "importacion/planillas/lectura") {
      pedidos.push({ ruta, cuerpo: texto });
      const nombre = texto.split(".")[0];
      if (nombre === "roto") return contestar({ codigo: "FormatoArchivoInvalidoError", mensaje: "No es una planilla" }, 422);
      return contestar({ planilla: planilla(nombre), diferencias: nombre === "Malo" ? [DIFERENCIA] : [] });
    }
    const cuerpo = texto ? JSON.parse(texto) : undefined;
    if (pedido.method === "POST") pedidos.push({ ruta, cuerpo });
    switch (ruta) {
      case "competencias":
        return contestar([
          { idCompetencia: 1, nombre: "Apertura", anio: 2026, tipo: null },
          { idCompetencia: 2, nombre: "LIGA", anio: 2026, tipo: null },
        ]);
      case "categorias":
        return contestar([
          { idCategoria: 1, nombre: "U13" },
          { idCategoria: 2, nombre: "U15" },
        ]);
      case "importacion/planillas/repetidas":
        return contestar(cuerpo.map((_: unknown, i: number) => repetidas[i] ?? null));
      case "importacion/planillas/recalculo":
        return contestar(cuerpo);
      case "importacion/planillas/vista-previa": {
        const club = cuerpo.planilla.local.club;
        const dudoso = lado(club, ambiguos.includes(club) ? { ambiguos: [AMBIGUO] } : { creara_club: true });
        const [local, visitante] = cuerpo.invertir ? [lado("Sur"), dudoso] : [dudoso, lado("Sur")];
        return contestar({ local, visitante, diferencias: [], ya_cargado: cuerpo.fecha === "2026-01-01" });
      }
      case "importacion/planillas": {
        const error = rechaza[cuerpo.planilla.local.club];
        if (error) return contestar(error, 409);
        const reporte = (nombre_club: string) => ({ nombre_club, jugadores_creados: [1], ids_por_indice: [1, 2] });
        return contestar({ local: reporte(cuerpo.planilla.local.club), visitante: reporte("Sur") }, 201);
      }
      default:
        return contestar([]); // las categorias de cada competencia
    }
  });
  return pedidos;
}

const elegir = async (...nombres: string[]) => {
  render(<ImportarPlanillas />, { wrapper: DatosNuevos });
  await userEvent.upload(
    await screen.findByLabelText("Planillas de partido"),
    nombres.map((nombre) => new File(["x"], nombre)),
  );
};
const fila = (nombre: string) => screen.getByRole("cell", { name: nombre }).closest("tr")!;
const confirmados = (pedidos: ReturnType<typeof simular>) =>
  pedidos.filter((p) => p.ruta === "importacion/planillas").map((p) => p.cuerpo);

it("un solo archivo abre su revision, con el destino del titulo", async () => {
  const pedidos = simular();
  await elegir("Norte.xlsx");
  expect(await screen.findByText(/Vista previa de Norte\.xlsx/)).toBeInTheDocument();
  expect(screen.getByLabelText("Competencia")).toHaveValue("2");
  expect(screen.getByLabelText("Categoría")).toHaveValue("2");
  expect(await screen.findByText(/Se creará el club «Norte»/)).toBeInTheDocument();

  const confirmar = screen.getByRole("button", { name: "Confirmar importación" });
  await waitFor(() => expect(confirmar).toBeEnabled());
  await userEvent.click(confirmar);
  expect(await screen.findByText(/Indicá la fecha del partido/)).toBeInTheDocument();
  expect(confirmados(pedidos)).toEqual([]);

  await userEvent.type(screen.getByLabelText("Fecha del partido"), "2026-05-01");
  await waitFor(() => expect(confirmar).toBeEnabled());
  await userEvent.click(confirmar);
  expect(await screen.findByRole("status")).toHaveTextContent(
    "Partido importado: Norte vs Sur, 2026-05-01. 4 jugadores: 2 nuevos y 2 que ya estaban.",
  );
  expect(fila("Norte.xlsx")).toHaveTextContent("Importado");
});

it("hay que resolver los ambiguos, e invertir los vuelve a preguntar y da vuelta los cuartos", async () => {
  const pedidos = simular({ ambiguos: ["Norte"] });
  await elegir("Norte.xlsx");
  await userEvent.type(await screen.findByLabelText("Fecha del partido"), "2026-05-01");
  await userEvent.type(screen.getByLabelText("Norte, Q1"), "60");
  await userEvent.type(screen.getByLabelText("Sur, Q1"), "50");
  await userEvent.selectOptions(await screen.findByLabelText("¿Quién es?"), "Ana Gómez (2012) · plantel actual");
  expect(screen.getByRole("status")).toHaveTextContent("Lista para importar");

  await userEvent.click(screen.getByRole("checkbox", { name: "Invertir local y visitante" }));
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Falta resolver 1 nombre"));
  const confirmar = screen.getByRole("button", { name: "Confirmar importación" });
  expect(confirmar).toBeDisabled();
  await userEvent.selectOptions(screen.getByLabelText("¿Quién es?"), "Ana Gómez (2012) · plantel actual");
  await userEvent.click(confirmar);
  await waitFor(() => expect(confirmados(pedidos)).toHaveLength(1));
  expect(confirmados(pedidos)[0]).toMatchObject({
    invertir: true,
    resoluciones_local: {},
    resoluciones_visitante: { 0: 9 },
    cuartos: [[50, 60]],
  });
});

it("un partido ya cargado no se puede confirmar, y al descartarlo queda como ya cargado", async () => {
  simular();
  await elegir("Norte.xlsx");
  await userEvent.type(await screen.findByLabelText("Fecha del partido"), "2026-01-01");
  expect(await screen.findByText(/Este partido ya está cargado/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Confirmar importación" })).toBeDisabled();
  await userEvent.click(screen.getByRole("button", { name: "Descartar" }));
  expect(fila("Norte.xlsx")).toHaveTextContent("Ya cargado");
});

it("en una tanda cada archivo va en su pedido y queda con su estado", async () => {
  const pedidos = simular({ ambiguos: ["Este"], repetidas: [null, 0, null] });
  await elegir("Norte.xlsx", "Norte2.pdf", "Este.xlsx", "roto.xlsx", "Malo.xlsx");
  await waitFor(() => expect(fila("Este.xlsx")).toHaveTextContent("Con nombres por resolver"));
  expect(fila("Norte.xlsx")).toHaveTextContent("Listo para revisar");
  expect(fila("Norte2.pdf")).toHaveTextContent("Es el mismo partido que Norte.xlsx.");
  expect(fila("roto.xlsx")).toHaveTextContent("RechazadoNo es una planilla");
  expect(fila("Malo.xlsx")).toHaveTextContent("no coincide con su fila TOTALES");
  expect(pedidos.filter((p) => p.ruta.endsWith("lectura"))).toHaveLength(5);
});

it("recalcular TOTALES avisa que cambia el resultado antes de aceptar", async () => {
  const pedidos = simular();
  await elegir("Malo.xlsx");
  await userEvent.click(await screen.findByRole("button", { name: "Recalcular totales de Malo.xlsx" }));
  const dialogo = screen.getByRole("dialog");
  expect(dialogo).toHaveTextContent("Malo, puntos: jugadores 58, TOTALES 60");
  expect(dialogo).toHaveTextContent("60-50 pasa a 58-50");
  expect(pedidos.some((p) => p.ruta.endsWith("recalculo"))).toBe(false);
  await userEvent.click(within(dialogo).getByRole("button", { name: "Recalcular" }));
  await waitFor(() => expect(fila("Malo.xlsx")).toHaveTextContent("Listo para revisar"));
  expect(fila("Malo.xlsx")).toHaveTextContent("TOTALES recalculados");
});

it("los tildados se importan juntos, y el que falla no frena a los demas", async () => {
  const pedidos = simular({
    rechaza: {
      Oeste: { codigo: "DatoInvalidoError", mensaje: "Algo no cierra" },
      Este: { codigo: "PartidoYaCargadoError", mensaje: "Ese partido ya estaba" },
    },
  });
  await elegir("Oeste.xlsx", "Este.xlsx", "Norte.xlsx");
  await userEvent.click(await screen.findByRole("checkbox", { name: "Seleccionar todos los listos" }));
  const importar = await screen.findByRole("button", { name: "Importar seleccionados (3)" });
  await userEvent.click(importar);
  expect(await screen.findByText(/Indicá la fecha para los partidos seleccionados/)).toBeInTheDocument();
  expect(confirmados(pedidos)).toEqual([]);

  await userEvent.type(screen.getByLabelText("Fecha del partido"), "2026-05-01");
  await userEvent.click(importar);
  await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Se importaron 1 de 3"));
  expect(screen.getByRole("status")).toHaveTextContent(
    "Tanda terminada: 1 importado, 1 ya cargado, 0 descartados y 1 rechazado.",
  );
  expect(fila("Oeste.xlsx")).toHaveTextContent("No se pudo importarAlgo no cierra");
  expect(fila("Este.xlsx")).toHaveTextContent("Ya cargado");
  expect(screen.getByRole("button", { name: "Revisar Oeste.xlsx" })).toBeEnabled(); // se puede reintentar
  expect(confirmados(pedidos)).toHaveLength(3);
});
