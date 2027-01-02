import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { File as ArchivoNativo } from "node:buffer";
import { afterEach, expect, it, vi } from "vitest";

import { BotonImportar, VistaPreviaLista } from "@/components/torneos/importar-lista";

import { DatosNuevos, simularApi } from "./api-falsa";

const LISTADO = {
  club: "ATENAS",
  categoria: "Infantíl",
  ciudad: "Córdoba",
  competencia: "APERTURA",
  temporada: "1",
  organizador: "Federación",
  anio: "2026",
  nombres: ["PEREZ, JUAN", "GOMEZ, LEO"],
};
const PREVIA = "POST /api/importacion/listas/vista-previa";
const CONFIRMAR = "POST /api/importacion/listas";

const jugador = (id: number, nombre_completo: string) => ({ id, nombre_completo, anioNacimiento: null });
const ambiguo = (indice: number, apellido: string, idCandidato: number) => ({
  indice,
  nombre_original: `${apellido}, J`,
  nombre: "J",
  apellido,
  candidatos: [{ jugador: jugador(idCandidato, `Juan ${apellido}`), ya_en_lista: false, tiene_vinculo_vigente: true }],
});
const VISTA = {
  nombre_club: "Atenas",
  id_club: 7,
  id_competencia: 1,
  id_categoria: 2,
  creara_club: false,
  habilitara_categoria: false,
  creara_inscripcion: true,
  nuevos: [{ indice: 3, nombre: "Leo", apellido: "Gomez" }],
  existentes: [],
  ambiguos: [ambiguo(0, "Perez", 11), ambiguo(1, "Diaz", 12)],
  repetidos: [{ indice: 4, indice_primero: 3, nombre: "Leo", apellido: "Gomez" }],
  ausentes_en_archivo: [],
};

function mostrar(extra: Parameters<typeof simularApi>[0] = {}) {
  const pedidos = simularApi({
    "GET /api/competencias": { cuerpo: [{ idCompetencia: 1, nombre: "Apertura", anio: 2026 }] },
    "GET /api/competencias/1/categorias": { cuerpo: [] },
    "GET /api/categorias": { cuerpo: [{ idCategoria: 2, nombre: "Infantil" }] },
    [PREVIA]: { cuerpo: VISTA },
    ...extra,
  });
  const cerrar = vi.fn();
  render(
    <VistaPreviaLista
      archivo={{ nombre: "lista.xlsx", listado: LISTADO }}
      club={{ idClub: 7, nombre: "Atenas" }}
      cerrar={cerrar}
    />,
    { wrapper: DatosNuevos },
  );
  return { pedidos, cerrar };
}

const boton = () => screen.findByRole("button", { name: "Confirmar importación" });
const quien = (nombre: string) => screen.getByRole("combobox", { name: "¿Quién es?", description: nombre });
const de = (pedidos: Request[], clave: string) =>
  pedidos.filter((p) => `${p.method} ${new URL(p.url).pathname}` === clave);

async function resolver() {
  await boton();
  await userEvent.selectOptions(quien("Perez, J"), "11");
  await userEvent.selectOptions(quien("Diaz, J"), "otro");
}

afterEach(() => vi.unstubAllGlobals());

// Vitest no puede pasar un archivo de jsdom a un pedido: en estos tests el formulario es el nativo
async function usarFormularioNativo() {
  const Nativo = (await new Response(new URLSearchParams()).formData()).constructor as typeof FormData;
  vi.stubGlobal(
    "FormData",
    class extends Nativo {
      append(campo: string, archivo: string | Blob) {
        const { name } = archivo as File;
        super.append(campo, new ArchivoNativo(["x"], name) as unknown as Blob);
      }
    },
  );
}

it("manda el archivo como formulario y avisa lo leido", async () => {
  await usarFormularioNativo();
  const pedidos = simularApi({ "POST /api/importacion/listas/lectura": { cuerpo: LISTADO } });
  const alLeer = vi.fn();
  render(<BotonImportar alLeer={alLeer} />, { wrapper: DatosNuevos });
  await userEvent.upload(screen.getByLabelText("Archivo de la lista"), new File(["x"], "lista.xlsx"));
  await waitFor(() => expect(alLeer).toHaveBeenCalledWith({ nombre: "lista.xlsx", listado: LISTADO }));
  expect(pedidos[0].headers.get("content-type")).toMatch(/^multipart\/form-data/);
  expect(await pedidos[0].text()).toContain('name="archivo"; filename="lista.xlsx"');
  expect(screen.getByLabelText("Archivo de la lista")).toHaveValue("");
});

it("si el archivo no se puede leer dice por que", async () => {
  await usarFormularioNativo();
  simularApi({
    "POST /api/importacion/listas/lectura": {
      estado: 422,
      cuerpo: { codigo: "FormatoArchivoInvalidoError", mensaje: "No es un listado." },
    },
  });
  const alLeer = vi.fn();
  render(<BotonImportar alLeer={alLeer} />, { wrapper: DatosNuevos });
  await userEvent.upload(screen.getByLabelText("Archivo de la lista"), new File(["x"], "otro.pdf"));
  expect(await screen.findByRole("alert")).toHaveTextContent("No es un listado.");
  expect(alLeer).not.toHaveBeenCalled();
});

it("avisa las diferencias con el destino sin contar mayusculas ni tildes", async () => {
  mostrar({ [PREVIA]: { cuerpo: { ...VISTA, nombre_club: "Belgrano" } } });
  expect(await screen.findByText(/club: el archivo dice «ATENAS» y elegiste «Belgrano»/)).toBeInTheDocument();
  expect(screen.queryByText(/competencia: el archivo dice/)).not.toBeInTheDocument();
  expect(screen.queryByText(/categoría: el archivo dice/)).not.toBeInTheDocument();
});

it("no confirma con ambiguos sin resolver; resueltos manda las elecciones y cierra", async () => {
  const resultado = { id_inscripcion: 5 };
  const { pedidos, cerrar } = mostrar({ [CONFIRMAR]: { estado: 201, cuerpo: resultado } });
  expect(await boton()).toBeDisabled();
  await resolver();
  await userEvent.click(screen.getByRole("checkbox", { name: /Leo Gomez \(fila 5\)/ }));
  expect(screen.getByRole("status")).toHaveTextContent("Se agregan 4 jugadores a la lista");
  await userEvent.click(await boton());
  await waitFor(() => expect(cerrar).toHaveBeenCalledWith(resultado));
  expect(await de(pedidos, CONFIRMAR)[0].json()).toEqual({
    listado: LISTADO,
    idCompetencia: 1,
    idCategoria: 2,
    idClub: null,
    resoluciones: { "0": 11, "1": null },
    repetidos_son_otros: [4],
  });
  // Al confirmar se revalida todo menos la vista previa
  expect(de(pedidos, PREVIA)).toHaveLength(1);
});

it("cambiar el club vuelve a pedir la vista previa y descarta lo elegido", async () => {
  const { pedidos } = mostrar();
  await resolver();
  await userEvent.selectOptions(screen.getByLabelText("Club"), "Club activo: Atenas");
  await waitFor(() => expect(de(pedidos, PREVIA)).toHaveLength(2));
  expect((await de(pedidos, PREVIA)[1].json()).idClub).toBe(7);
  expect(await boton()).toBeDisabled();
  expect(quien("Perez, J")).toHaveValue("");
});

it("si confirmar falla queda abierta con el motivo y lo elegido", async () => {
  const { cerrar } = mostrar({
    [CONFIRMAR]: { estado: 409, cuerpo: { codigo: "Conflicto", mensaje: "Ya cambió la lista." } },
  });
  await resolver();
  await userEvent.click(await boton());
  expect(await screen.findByRole("alert")).toHaveTextContent("Ya cambió la lista.");
  expect(quien("Perez, J")).toHaveValue("11");
  expect(await boton()).toBeEnabled();
  expect(cerrar).not.toHaveBeenCalled();
});

it("descartar cierra sin importar", async () => {
  const { pedidos, cerrar } = mostrar();
  await boton();
  await userEvent.click(screen.getByRole("button", { name: "Descartar" }));
  expect(cerrar).toHaveBeenCalledWith();
  expect(de(pedidos, CONFIRMAR)).toHaveLength(0);
});
