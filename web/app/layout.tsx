import type { Metadata } from "next";
import localFont from "next/font/local";
import type { ReactNode } from "react";

import { ProveedorDatos } from "@/components/proveedor-datos";
import { LEMA_APP, NOMBRE_APP } from "@/lib/marca";
import { SCRIPT_TEMA } from "@/lib/tema-script";

import "./globals.css";

// La letra viaja con la app: tiene que funcionar sin internet
const plex = localFont({ src: "./fuentes/IBMPlexSans.ttf", variable: "--font-plex", weight: "100 700" });

export const metadata: Metadata = { title: NOMBRE_APP, description: LEMA_APP };

export default function LayoutRaiz({ children }: { children: ReactNode }) {
  // suppressHydrationWarning: SCRIPT_TEMA puede sacar la clase `dark` antes de que React arranque
  return (
    <html lang="es" className={`${plex.variable} dark`} suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: SCRIPT_TEMA }} />
      </head>
      <body className="min-h-dvh antialiased">
        <ProveedorDatos>{children}</ProveedorDatos>
      </body>
    </html>
  );
}
