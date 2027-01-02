"use client";

import { ConSesion, Redirigir } from "@/components/con-sesion";

/** La direccion que abre la ventana. Con una sesion recordada entra directo; si no, pide iniciarla. */
export default function Portada() {
  return <ConSesion>{({ usuario }) => <Redirigir a={usuario ? "/inicio" : "/login"} />}</ConSesion>;
}
