import { beforeEach, describe, expect, it, vi } from "vitest";

import { api, pedir } from "@/lib/api/cliente";
import { ErrorApi } from "@/lib/api/errores";
import { leerToken } from "@/lib/api/token";

import { SESION, simularApi } from "./api-falsa";

const abrirVentana = (direccion: string) => window.history.replaceState(null, "", direccion);
const pedirSesion = () => pedir(api.GET("/api/sesion"));
const errorDe = async (promesa: Promise<unknown>): Promise<ErrorApi> => {
  const error: unknown = await promesa.then(
    () => null,
    (e: unknown) => e,
  );
  expect(error).toBeInstanceOf(ErrorApi);
  return error as ErrorApi;
};

beforeEach(() => abrirVentana("/"));

describe("token", () => {
  it("lo toma de la direccion, lo saca de la barra y lo recuerda", () => {
    abrirVentana("/clubes?orden=nombre#t=abc_123-x");

    expect(leerToken()).toBe("abc_123-x");
    expect(window.location.href).toBe(`${window.location.origin}/clubes?orden=nombre`);
    expect(leerToken()).toBe("abc_123-x");
  });

  it("uno nuevo reemplaza al guardado", () => {
    abrirVentana("/#t=viejo");
    leerToken();
    abrirVentana("/#t=nuevo");
    expect(leerToken()).toBe("nuevo");
  });

  it("sin token devuelve null", () => {
    expect(leerToken()).toBeNull();
  });
});

describe("pedidos", () => {
  it("van a la direccion de la ventana, con el token", async () => {
    abrirVentana("/#t=abc");
    const pedidos = simularApi({ "GET /api/sesion": { cuerpo: SESION } });

    expect(await pedirSesion()).toEqual(SESION);
    expect(pedidos[0].url).toBe(`${window.location.origin}/api/sesion`);
    expect(pedidos[0].headers.get("Authorization")).toBe("Bearer abc");
  });

  it("un 204 no trae datos", async () => {
    simularApi({ "DELETE /api/sesion": { estado: 204 } });
    expect(await pedir(api.DELETE("/api/sesion"))).toBeUndefined();
  });
});

describe("errores", () => {
  it("un error de la app conserva su codigo, su mensaje y el correlation_id", async () => {
    simularApi({
      "POST /api/clubes": {
        estado: 409,
        cuerpo: { codigo: "ClubYaExisteError", mensaje: "Ya existe ese club", correlation_id: "id-1", campos: [] },
      },
    });

    const error = await errorDe(pedir(api.POST("/api/clubes", { body: { nombre: "Atenas" } })));

    expect(error).toMatchObject({
      codigo: "ClubYaExisteError",
      message: "Ya existe ese club",
      estado: 409,
      correlationId: "id-1",
    });
  });

  it("sin la API avisa que hay que volver a abrir la aplicacion", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
    expect(await errorDe(pedirSesion())).toMatchObject({
      codigo: "sin_conexion",
      message: "StatsPro no responde. Cerrá la aplicación y volvé a abrirla.",
    });
  });

  it("si contesta otro programa, es lo mismo que no tener la API", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("Internal Server Error", { status: 500 }));
    expect(await errorDe(pedirSesion())).toMatchObject({ codigo: "sin_conexion", estado: 500 });
  });

  it("con un token que no sirve explica como abrirla bien", async () => {
    simularApi({ "GET /api/sesion": { estado: 401, cuerpo: { codigo: "token_invalido", mensaje: "No autorizado." } } });
    const error = await errorDe(pedirSesion());
    expect(error.message).toContain("abrí la aplicación desde su ícono");
  });
});
