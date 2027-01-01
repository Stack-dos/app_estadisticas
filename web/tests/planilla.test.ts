import { describe, expect, it } from "vitest";

import { leerPeriodos, type Periodos } from "@/components/partidos/puntos-por-cuarto";
import {
  type Celdas,
  EDICION_VACIA,
  edicionDe,
  erroresDeFilas,
  erroresDeTotales,
  estadisticas,
  type Fila,
  puntosDe,
  puntosDeTotales,
  sumar,
  totalesDe,
} from "@/components/planilla-boxscore/modelo";
import type { FilaBoxscore } from "@/lib/api/partidos";
import { leerMinutos, textoMinutos } from "@/lib/minutos";

const fila = (celdas: Celdas, cambio: Partial<Fila> = {}): Fila => ({
  ...EDICION_VACIA,
  clave: "j1",
  idJugador: 1,
  titulo: "Ana Gómez",
  celdas,
  ...cambio,
});
const errores = (...filas: Fila[]) => erroresDeFilas(filas).map(({ campo, mensaje }) => `${campo}: ${mensaje}`);

const GUARDADA: FilaBoxscore = {
  idPartido: 1, idJugador: 1, idClub: 7, nombreJugador: "Ana Gómez", nombreClub: "Atenas", minutosJugados: 0, puntos: 0,
  t2c: 0, t2l: 0, t3c: 0, t3l: 0, t1c: 0, t1l: 0, rebotesDef: 0, rebotesOf: 0, rebotesTotales: 0, asistencias: 0,
  recuperos: 0, perdidas: 0, taponesRecibidos: 0, taponesRealizados: 0, faltasRecibidas: 0, faltasCometidas: 0,
}; // prettier-ignore

describe("minutos", () => {
  it.each([
    ["25", 25],
    ["12,5", 12.5],
    ["12.5", 12.5],
    ["13:30", 13.5],
  ])("%s se lee", (texto, valor) => expect(leerMinutos(texto)).toBe(valor));
  it.each(["-3", "13:75", "abc", "1:2:3", "1e2"])("%s no son minutos", (texto) => expect(leerMinutos(texto)).toBeNull());
  it("lo guardado se muestra como reloj y se vuelve a leer igual", () => {
    expect(textoMinutos(25)).toBe("25:00");
    expect(textoMinutos(13 + 29 / 60)).toBe("13:29");
    expect(leerMinutos("13:29")).toBe(13 + 29 / 60);
    expect(textoMinutos(12.9999)).toBe("13:00");
  });
});

describe("puntos y sumas", () => {
  it("salen de los tiros", () => {
    const filas = [fila({ t2c: "3", t2l: "5", t3c: "1", t3l: "2" }), fila({ t1c: "4", t1l: "4" }, { clave: "j2" })];
    expect(puntosDe(sumar(filas))).toBe(13);
    expect(sumar(filas).t2l).toBe(5);
  });
});

describe("errores", () => {
  it("una planilla bien cargada no tiene", () => {
    expect(errores(fila({ minutosJugados: "12:30", t2c: "2", t2l: "2", asistencias: " 3 " }), fila({}))).toEqual([]);
  });

  it("dice la columna de lo que no es un numero, es negativo o tiene decimales", () => {
    expect(errores(fila({ asistencias: "x", recuperos: "-1", perdidas: "1,5" }))).toEqual([
      "asistencias: AST tiene que ser un número entero, sin signo",
      "recuperos: REC tiene que ser un número entero, sin signo",
      "perdidas: PER tiene que ser un número entero, sin signo",
    ]);
  });

  it.each(["2", "3", "1"] as const)("T%sC no puede ser mayor que los lanzados", (tiro) => {
    const [convertidos, lanzados] = [`t${tiro}c`, `t${tiro}l`] as const;
    expect(errores(fila({ [convertidos]: "3", [lanzados]: "2" }))).toEqual([
      `${convertidos}: T${tiro}C (3) es mayor que T${tiro}L (2)`,
    ]);
  });

  it("nadie juega mas de 50 minutos", () => {
    expect(errores(fila({ minutosJugados: "50" }))).toEqual([]);
    expect(errores(fila({ minutosJugados: "50:01" }))).toEqual(["minutosJugados: Min no puede pasar de 50"]);
  });

  it("el dorsal es un numero, y uno guardado se cambia pero no se borra", () => {
    expect(errores(fila({}, { dorsal: "00" }))).toEqual([]);
    expect(errores(fila({}, { dorsal: "7a" }))).toEqual(["dorsal: el dorsal tiene que ser un número"]);
    const guardada = { dorsal: "9", titular: null, enCero: false };
    expect(errores(fila({}, { dorsal: "10", guardada }))).toEqual([]);
    expect(errores(fila({}, { guardada }))).toEqual(["dorsal: el dorsal se puede cambiar, pero no borrar (era 9)"]);
  });

  it("una fila a mano necesita nombre, apellido y estadisticas; vacia se ignora", () => {
    const aMano = (celdas: Celdas, cambio = {}) => fila(celdas, { clave: "n0", idJugador: null, ...cambio });
    expect(errores(aMano({}))).toEqual([]);
    expect(errores(aMano({ asistencias: "1" }))).toEqual(["nombre: falta el nombre", "apellido: falta el apellido"]);
    expect(errores(aMano({}, { nombre: "Eva", apellido: "Sosa" }))[0]).toContain("no tiene estadísticas");
  });
});

describe("lo que se manda", () => {
  it("solo los que jugaron, con los puntos calculados", () => {
    const [ana, ...otros] = estadisticas([fila({ t3c: "2", t3l: "4", minutosJugados: "10" }), fila({}, { clave: "j2" })]);
    expect(otros).toEqual([]);
    expect(ana).toMatchObject({ idJugador: 1, puntos: 6, t3l: 4, minutosJugados: 10, dorsal: null, titular: null });
  });

  it("con un titular marcado, los demas son suplentes", () => {
    const filas = [fila({}, { titular: true }), fila({ asistencias: "1" }, { clave: "j2", idJugador: 2 })];
    expect(estadisticas(filas).map((e) => e.titular)).toEqual([true, false]);
  });

  it("al editar conserva a quien estaba en la planilla sin haber jugado", () => {
    const edicion = edicionDe({ ...GUARDADA, dorsal: "9", titular: false });
    expect(estadisticas([fila({}, edicion)])).toEqual([expect.objectContaining({ dorsal: "9", titular: false })]);
  });

  it("al editar, borrar todo lo de un jugador lo saca del partido", () => {
    const edicion = edicionDe({ ...GUARDADA, asistencias: 3 });
    expect(edicion.celdas).toEqual({ asistencias: "3" });
    expect(estadisticas([fila({}, { ...edicion, celdas: {} })])).toEqual([]);
  });
});

describe("totales de un equipo", () => {
  it("con tiros los puntos se calculan, y sin tiros valen los escritos", () => {
    expect(puntosDeTotales({ celdas: { t2c: "10", t2l: "20" }, puntos: "99" })).toBe(20);
    expect(totalesDe({ celdas: {}, puntos: "61" }, 8)).toMatchObject({ idClub: 8, puntos: 61, t2c: 0 });
    expect(totalesDe({ celdas: {}, puntos: "61" }, 8)).not.toHaveProperty("minutosJugados");
  });
  it("sin nada pide al menos los puntos", () => {
    expect(erroresDeTotales({ celdas: {}, puntos: "" })[0]).toMatchObject({ campo: "puntos" });
    expect(erroresDeTotales({ celdas: {}, puntos: "6x" })[0]).toMatchObject({ campo: "puntos" });
    expect(erroresDeTotales({ celdas: {}, puntos: "0" })).toEqual([]);
  });
});

describe("puntos por cuarto", () => {
  const leer = (periodos: Periodos, totales: [number, number] = [30, 20]) =>
    leerPeriodos(periodos, ["Atenas", "Unión"], totales);
  it("vacios no se mandan", () => expect(leer([["", ""], ["", ""]])).toEqual({ pares: [] })); // prettier-ignore
  it("completos y que suman, si", () => {
    expect(leer([["10", "20"], ["20", "0"], ["", ""]])).toEqual({ pares: [[10, 20], [20, 0]] }); // prettier-ignore
  });
  it.each<[string, Periodos, string]>([
    ["falta un equipo", [["10", ""]], "Completá los puntos de los dos equipos en Q1."],
    ["falta un periodo del medio", [["10", "5"], ["", ""], ["20", "15"]], "Completá los puntos de los dos equipos en Q2."],
    ["no es un numero", [["x", "5"]], "Los puntos de Q1 tienen que ser números enteros, sin signo."],
    ["no suman", [["30", "19"]], "Los cuartos de Unión suman 19 y el equipo tiene 20 puntos."],
  ])("%s", (_, periodos, error) => expect(leer(periodos)).toEqual({ error })); // prettier-ignore
});
