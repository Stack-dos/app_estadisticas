import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";

import Login from "@/app/(acceso)/login/page";
import Registro from "@/app/(acceso)/registro/page";

import { DatosNuevos, SESION, simularApi } from "./api-falsa";

const escribir = async (etiqueta: string, texto: string) => userEvent.type(screen.getByLabelText(etiqueta), texto);

it.each([false, true])("inicia la sesion con Enter y manda si hay que recordarla: %s", async (recordar) => {
  const pedidos = simularApi({ "POST /api/sesion": { cuerpo: SESION } });
  render(<Login />, { wrapper: DatosNuevos });

  if (recordar) await userEvent.click(screen.getByLabelText("Recordarme"));
  await escribir("Email", "ana@club.com");
  await escribir("Contraseña", "secreta-123{Enter}");

  expect(pedidos).toHaveLength(1);
  expect(await pedidos[0].json()).toEqual({ email: "ana@club.com", password: "secreta-123", recordar });
});

it("con datos incorrectos muestra el mensaje de la API y no borra lo escrito", async () => {
  simularApi({
    "POST /api/sesion": {
      estado: 401,
      cuerpo: { codigo: "CredencialesInvalidasError", mensaje: "Email o contraseña incorrectos", correlation_id: "id-1" },
    },
  });
  render(<Login />, { wrapper: DatosNuevos });
  await escribir("Email", "ana@club.com");
  await userEvent.click(screen.getByRole("button", { name: "Ingresar" }));

  const aviso = await screen.findByRole("alert");
  expect(aviso).toHaveTextContent("Email o contraseña incorrectos");
  expect(aviso).not.toHaveTextContent("id-1"); // el codigo es para buscar una falla, y esto no lo es
  expect(screen.getByLabelText("Email")).toHaveValue("ana@club.com");
  expect(screen.getByRole("button", { name: "Ingresar" })).toBeEnabled();
});

it("la contraseña se puede ver mientras se escribe", async () => {
  render(<Login />, { wrapper: DatosNuevos });
  const clave = screen.getByLabelText("Contraseña");
  expect(clave).toHaveAttribute("type", "password");
  await userEvent.click(screen.getByRole("button", { name: "Mostrar contraseña" }));
  expect(clave).toHaveAttribute("type", "text");
  await userEvent.click(screen.getByRole("button", { name: "Ocultar contraseña" }));
  expect(clave).toHaveAttribute("type", "password");
});

it("registra una cuenta", async () => {
  const pedidos = simularApi({ "POST /api/usuarios": { estado: 201, cuerpo: SESION } });
  render(<Registro />, { wrapper: DatosNuevos });
  await escribir("Nombre", "Ana");
  await escribir("Email", "ana@club.com");
  await escribir("Contraseña", "secreta-123");
  await userEvent.click(screen.getByRole("button", { name: "Registrarme" }));
  expect(await pedidos[0].json()).toEqual({ nombre: "Ana", email: "ana@club.com", password: "secreta-123" });
});
