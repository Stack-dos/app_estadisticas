"use client";

import Link from "next/link";

import { Campo, CampoClave } from "@/components/campo";
import { Formulario } from "@/components/formulario";
import { Button } from "@/components/ui/button";
import { useAccionesSesion } from "@/lib/api/sesion";

export default function Login() {
  const { iniciarSesion } = useAccionesSesion();
  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-extrabold">Iniciar sesión</h1>
      <Formulario
        boton="Ingresar"
        siFalla="No se pudo iniciar la sesión"
        alEnviar={({ email = "", password = "", recordar }) =>
          iniciarSesion({ email, password, recordar: recordar !== undefined })
        }
        secundarios={
          <>
            <Button asChild variant="ghost">
              <Link href="/registro">Crear cuenta</Link>
            </Button>
            <Button asChild variant="ghost">
              <Link href="/guia">¿Cómo se usa?</Link>
            </Button>
          </>
        }
      >
        <Campo etiqueta="Email" name="email" type="email" autoComplete="username" autoFocus />
        <CampoClave etiqueta="Contraseña" name="password" autoComplete="current-password" />
        <label className="flex min-h-11 items-center gap-3">
          <input type="checkbox" name="recordar" className="size-5 accent-ring" />
          Recordarme
        </label>
      </Formulario>
    </div>
  );
}
