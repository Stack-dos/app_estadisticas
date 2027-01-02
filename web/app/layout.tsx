import type { Metadata } from "next";
import localFont from "next/font/local";
import type { ReactNode } from "react";

import { AvisoVersion } from "@/components/aviso-version";
import { ProveedorDatos } from "@/components/proveedor-datos";
import { LEMA_APP, NOMBRE_APP } from "@/lib/marca";
import { SCRIPT_TEMA } from "@/lib/tema-script";

import "./globals.css";

// La letra viaja con la app: tiene que funcionar sin internet
const archivo = localFont({
  src: "./fuentes/Archivo.woff2",
  variable: "--font-archivo",
  weight: "100 900",
  // Es una letra variable tambien en el ancho: `cifra` (globals.css) la usa angosta
  declarations: [{ prop: "font-stretch", value: "62% 125%" }],
});

export const metadata: Metadata = { title: NOMBRE_APP, description: LEMA_APP };

export default function LayoutRaiz({ children }: { children: ReactNode }) {
  // suppressHydrationWarning: SCRIPT_TEMA puede sacar la clase `dark` antes de que React arranque
  return (
    <html lang="es" className={`${archivo.variable} dark`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: SCRIPT_TEMA }} />
      </head>
      <body className="min-h-dvh antialiased">
        <AvisoVersion />
        <ProveedorDatos>{children}</ProveedorDatos>
      </body>
    </html>
  );
}
