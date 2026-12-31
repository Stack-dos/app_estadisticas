"use client";

import Link from "next/link";

import { Campo, CampoClave } from "@/components/campo";
import { Formulario } from "@/components/formulario";
import { Button } from "@/components/ui/button";
import { useAccionesSesion } from "@/lib/api/sesion";

export default function Registro() {
  const { registrar } = useAccionesSesion();
  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <h1 className="text-3xl font-extrabold">Crear cuenta</h1>
        <p className="text-muted-foreground">Registrate como entrenador. Después creás o elegís tu club.</p>
      </div>
      <Formulario
        boton="Registrarme"
        siFalla="No se pudo crear la cuenta"
        alEnviar={({ nombre = "", email = "", password = "" }) => registrar({ nombre, email, password })}
        secundarios={
          <Button asChild variant="ghost">
            <Link href="/login">Ya tengo cuenta</Link>
          </Button>
        }
      >
        <Campo etiqueta="Nombre" name="nombre" autoComplete="name" autoFocus />
        <Campo etiqueta="Email" name="email" type="email" autoComplete="username" />
        <CampoClave etiqueta="Contraseña" name="password" autoComplete="new-password" />
      </Formulario>
    </div>
  );
}
