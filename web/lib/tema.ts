"use client";

import { useSyncExternalStore } from "react";

import { CLAVE_TEMA } from "@/lib/tema-script";

export type Tema = "oscuro" | "claro";

const EVENTO_TEMA = "statspro:tema";

export function cambiarTema(tema: Tema): void {
  document.documentElement.classList.toggle("dark", tema === "oscuro");
  try {
    localStorage.setItem(CLAVE_TEMA, tema);
  } catch {
    // Sin almacenamiento el tema cambia igual, pero no se recuerda
  }
  window.dispatchEvent(new Event(EVENTO_TEMA));
}

function suscribir(avisar: () => void): () => void {
  window.addEventListener(EVENTO_TEMA, avisar);
  return () => window.removeEventListener(EVENTO_TEMA, avisar);
}

const leerTema = (): Tema => (document.documentElement.classList.contains("dark") ? "oscuro" : "claro");
const temaDelHtml = (): Tema => "oscuro";

/** El tema que se esta viendo. La verdad es la clase `dark` del `<html>`, no una copia en el estado de React. */
export function useTema(): Tema {
  return useSyncExternalStore(suscribir, leerTema, temaDelHtml);
}
