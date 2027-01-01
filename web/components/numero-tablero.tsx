/**
 * Un numero que llega girando, como en el tablero de un estadio. Cada digito es una ventanita de un renglon de alto
 * sobre una tira del 0 al 9, que se desliza hasta el suyo. El lector de pantalla lee el numero comun.
 */
export function NumeroTablero({ valor }: { valor: number }) {
  return (
    <span className="inline-flex">
      <span className="sr-only">{valor}</span>
      {[...String(valor)].map((digito, i) => (
        <span key={i} aria-hidden className="h-[1em] overflow-hidden">
          <span
            className="block animate-rodar rodillo"
            style={{ transform: `translateY(-${digito}em)`, animationDelay: `${i * 90}ms` }}
          />
        </span>
      ))}
    </span>
  );
}
