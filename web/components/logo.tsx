import { NOMBRE_APP } from "@/lib/marca";
import { cn } from "@/lib/utils";

/** El isotipo y el nombre de la app. */
export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn("flex items-center gap-2.5 text-xl font-extrabold", className)}>
      {/* Un SVG no necesita el optimizador de next/image, que ademas no existe en una exportacion estatica */}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src="/logo/statspro-isotipo.svg" alt="" className="size-[1.7em]" />
      {NOMBRE_APP}
    </span>
  );
}
