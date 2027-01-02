import type { ReactNode } from "react";

import { MarcoAcceso } from "@/components/marco-acceso";

export default function LayoutAcceso({ children }: { children: ReactNode }) {
  return <MarcoAcceso>{children}</MarcoAcceso>;
}
