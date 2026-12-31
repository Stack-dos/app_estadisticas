import { Campo } from "@/components/campo";
import type { Valores } from "@/components/formulario";
import { errorDeDato } from "@/lib/api/errores";
import type { DatosJugador } from "@/lib/api/jugadores";

/** Los tres datos de un jugador, para el alta y la edicion. */
export function CamposJugador({ inicial }: { inicial?: DatosJugador }) {
  return (
    <>
      <Campo etiqueta="Nombre" name="nombre" defaultValue={inicial?.nombre} autoComplete="off" autoFocus />
      <Campo etiqueta="Apellido" name="apellido" defaultValue={inicial?.apellido} autoComplete="off" />
      <Campo
        etiqueta="Año de nacimiento (opcional)"
        name="anio"
        defaultValue={inicial?.anioNacimiento ?? ""}
        inputMode="numeric"
        autoComplete="off"
      />
    </>
  );
}

/** Pasa lo escrito a lo que espera la API. El rango del año lo revisa ella; aca, solo que sea un numero. */
export function leerJugador({ nombre = "", apellido = "", anio = "" }: Valores): DatosJugador {
  const texto = anio.trim();
  if (texto && !/^\d+$/.test(texto)) throw errorDeDato("El año de nacimiento debe ser un número entero.");
  return { nombre: nombre.trim(), apellido: apellido.trim(), anioNacimiento: texto ? Number(texto) : null };
}
