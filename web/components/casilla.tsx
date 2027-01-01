import type { ComponentProps, ReactNode } from "react";

/** Una casilla para tildar. El texto tambien se puede apretar. */
export function Casilla({ children, ...input }: ComponentProps<"input"> & { children: ReactNode }) {
  return (
    <label className="flex min-h-11 cursor-pointer items-center gap-3 rounded-lg px-2 transition-colors hover:bg-muted">
      <input type="checkbox" {...input} className="size-5 shrink-0 cursor-pointer accent-primary" />
      <span>{children}</span>
    </label>
  );
}
