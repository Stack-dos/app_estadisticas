import { useId } from "react";

interface Props<Valor extends string> {
  /** Que se elige. Lo leen los lectores de pantalla. */
  nombre: string;
  opciones: readonly { valor: Valor; texto: string }[];
  elegida: Valor;
  alElegir: (valor: Valor) => void;
}

/** Dos o tres opciones a la vista, de las que se elige una. Por dentro son `radio`: se cambian con las flechas. */
export function Opciones<Valor extends string>({ nombre, opciones, elegida, alElegir }: Props<Valor>) {
  const grupo = useId();
  return (
    <fieldset className="flex flex-wrap gap-0.5 rounded-full bg-card p-1">
      <legend className="sr-only">{nombre}</legend>
      {opciones.map(({ valor, texto }) => (
        <label
          key={valor}
          className="relative flex h-11 cursor-pointer items-center rounded-full px-5 font-semibold transition-colors hover:bg-muted has-checked:bg-primary has-checked:text-primary-foreground has-focus-visible:ring-3 has-focus-visible:ring-ring"
        >
          <input
            type="radio"
            name={grupo}
            checked={valor === elegida}
            onChange={() => alElegir(valor)}
            className="absolute inset-0 cursor-pointer appearance-none rounded-full outline-none"
          />
          <span className="pointer-events-none relative">{texto}</span>
        </label>
      ))}
    </fieldset>
  );
}
