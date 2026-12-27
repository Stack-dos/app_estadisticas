import { CircleAlert } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import type { ErrorApi } from "@/lib/api/errores";

interface Props {
  error: ErrorApi;
  /** Que no se pudo hacer, por ejemplo "No se pudieron cargar los clubes". */
  titulo: string;
  alReintentar?: () => void;
}

/** Un error de la API: que fallo y que hacer. Si es una falla nuestra, tambien el codigo para encontrarla en el log. */
export function AvisoError({ error, titulo, alReintentar }: Props) {
  return (
    <Alert variant="destructive" className="max-w-xl">
      <CircleAlert aria-hidden />
      <AlertTitle>{titulo}</AlertTitle>
      <AlertDescription className="space-y-3">
        <p>{error.message}</p>
        {error.correlationId && error.estado >= 500 && (
          <p className="text-muted-foreground">Código del error: {error.correlationId}</p>
        )}
        {alReintentar && (
          <Button variant="outline" size="sm" onClick={alReintentar}>
            Reintentar
          </Button>
        )}
      </AlertDescription>
    </Alert>
  );
}
