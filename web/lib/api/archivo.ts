/** Un archivo no entra en un JSON: viaja como en un formulario. Sirve para los pedidos que reciben un `archivo`. */
export function conArchivo(archivo: File) {
  const cuerpo = new FormData();
  cuerpo.append("archivo", archivo);
  return {
    body: { archivo: archivo.name }, // solo para los tipos: lo que viaja es `cuerpo`
    bodySerializer: () => cuerpo,
  };
}
