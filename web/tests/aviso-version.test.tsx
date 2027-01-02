import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it } from "vitest";

import { AvisoVersion } from "@/components/aviso-version";

import { simularApi } from "./api-falsa";

const NUEVA = { tag: "v1.3.0", url: "https://github.com/x/releases/v1.3.0" };
const conVersion = (cuerpo: unknown) =>
  simularApi({ "GET /api/version/nueva": { cuerpo }, "POST /api/version/omitida": { estado: 204 } });

it("avisa la version nueva y lleva a descargarla", async () => {
  conVersion(NUEVA);
  render(<AvisoVersion />);
  expect(await screen.findByRole("status")).toHaveTextContent("Hay una versión nueva de StatsPro: 1.3.0.");
  const descargar = screen.getByRole("link", { name: "Descargar" });
  expect(descargar).toHaveAttribute("href", NUEVA.url);
  expect(descargar).toHaveAttribute("target", "_blank");
});

it("omitir la recuerda, y 'Ahora no' solo cierra", async () => {
  const pedidos = conVersion(NUEVA);
  const { unmount } = render(<AvisoVersion />);
  await userEvent.click(await screen.findByRole("button", { name: "Ahora no" }));
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
  expect(pedidos).toHaveLength(1);
  unmount();

  render(<AvisoVersion />);
  await userEvent.click(await screen.findByRole("button", { name: "Omitir esta versión" }));
  expect(screen.queryByRole("status")).not.toBeInTheDocument();
  expect(await pedidos.at(-1)!.json()).toEqual({ tag: "v1.3.0" });
});

it.each([
  ["no hay una nueva", { cuerpo: null }],
  ["la API falla", { estado: 500, cuerpo: {} }],
])("si %s, no muestra nada", async (_, respuesta) => {
  const pedidos = simularApi({ "GET /api/version/nueva": respuesta });
  const { container } = render(<AvisoVersion />);
  await waitFor(() => expect(pedidos).toHaveLength(1));
  expect(container).toBeEmptyDOMElement();
});
