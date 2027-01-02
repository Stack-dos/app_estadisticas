/** "1 jugador", "3 jugadores". El plural es el singular con "s", salvo que se diga otro. */
export function cantidad(numero: number, singular: string, plural = `${singular}s`): string {
  return `${numero} ${numero === 1 ? singular : plural}`;
}

/** Sin tildes, mayusculas ni espacios en los bordes, para comparar. Lo mismo que `normalizar_texto` en Python. */
export const normalizar = (texto: string) => texto.trim().normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

/** Si el nombre tiene todas las palabras buscadas, en cualquier orden: "perez ju" encuentra a "Juan Pérez". */
export function coincide(nombre: string, busqueda: string): boolean {
  const normalizado = normalizar(nombre);
  return normalizar(busqueda)
    .split(/\s+/)
    .every((palabra) => normalizado.includes(palabra));
}

/** La fecha de hoy en esta PC, como la pide un `<input type="date">`: AAAA-MM-DD. */
export function hoy(): string {
  const ahora = new Date();
  const dos = (numero: number) => String(numero).padStart(2, "0");
  return `${ahora.getFullYear()}-${dos(ahora.getMonth() + 1)}-${dos(ahora.getDate())}`;
}

/** Una fecha de la API escrita para leer: "2026-05-01" es "1 may 2026", segun el formato. */
export const textoFecha = (fecha: string, formato: Intl.DateTimeFormatOptions) =>
  // Con la hora, la fecha es la de esta PC. "2026-05-01" solo es medianoche en Londres: aca daria el dia anterior
  new Date(`${fecha}T00:00`).toLocaleDateString("es-AR", formato);

/** Un promedio, siempre con un decimal: "9,0". */
export const decimal = (numero: number) =>
  numero.toLocaleString("es-AR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
