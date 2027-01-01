/** 13.4833 es "13:29", como lo muestra Gesdeportiva. Los minutos justos van sin segundos: 25 es "25". */
export function textoMinutos(minutos: number): string {
  const segundos = Math.round(minutos * 60);
  const resto = segundos % 60;
  return resto === 0 ? String(segundos / 60) : `${Math.floor(segundos / 60)}:${String(resto).padStart(2, "0")}`;
}

/** Lee "25", "12,5", "12.5" o "13:29". Devuelve `null` si no son minutos. */
export function leerMinutos(texto: string): number | null {
  const reloj = /^(\d+):([0-5]\d)$/.exec(texto);
  if (reloj) return Number(reloj[1]) + Number(reloj[2]) / 60;
  return /^\d+([.,]\d+)?$/.test(texto) ? Number(texto.replace(",", ".")) : null;
}
