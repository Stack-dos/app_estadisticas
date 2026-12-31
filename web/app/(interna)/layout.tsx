import type { ReactNode } from "react";

import { MarcoInterno } from "@/components/marco-interno";

// "(interna)" agrupa pantallas para que compartan este layout. Los parentesis hacen que no aparezca en la direccion.
export default function LayoutInterno({ children }: { children: ReactNode }) {
  return <MarcoInterno>{children}</MarcoInterno>;
}
