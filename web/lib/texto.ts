/** "1 jugador", "3 jugadores". El plural es el singular con "s", salvo que se diga otro. */
export function cantidad(numero: number, singular: string, plural = `${singular}s`): string {
  return `${numero} ${numero === 1 ? singular : plural}`;
}
