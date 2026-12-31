import { createLucideIcon } from "lucide-react";

/** Lucide no trae una pelota de basquet. Esta respeta su grilla de 24 px y su trazo de 2, para no desentonar. */
export const IconoBasquet = createLucideIcon("basquet", [
  ["circle", { cx: "12", cy: "12", r: "10", key: "borde" }],
  ["path", { d: "M12 2v20", key: "vertical" }],
  ["path", { d: "M2 12h20", key: "horizontal" }],
  ["path", { d: "M4.93 4.93a10 10 0 0 1 0 14.14", key: "izquierda" }],
  ["path", { d: "M19.07 4.93a10 10 0 0 0 0 14.14", key: "derecha" }],
]);
