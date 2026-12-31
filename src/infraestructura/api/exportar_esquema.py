"""Exporta el contrato de la API a `web/openapi.json`, de donde salen los tipos del front (US-237).

    cd src && uv run python -m infraestructura.api.exportar_esquema  # o `make tipos_api`, con los tipos

El archivo va en el repo: el front se puede compilar sin Python, y un cambio en la API se ve en la PR.
`tests/integration/test_api_esquema.py` falla si quedo viejo.
"""

import json
from pathlib import Path

from fastapi import FastAPI

from infraestructura.api.app import crear_api
from infraestructura.api.servidor import contexto_de_escritorio

ARCHIVO_ESQUEMA = Path(__file__).resolve().parents[3] / "web" / "openapi.json"


def esquema_de(app: FastAPI) -> str:
    """El contrato OpenAPI en JSON. Sin la version de la app: cada release obligaria a regenerarlo sin ningun cambio."""
    esquema = app.openapi()
    return json.dumps({**esquema, "info": {**esquema["info"], "version": "-"}}, ensure_ascii=False, indent=2) + "\n"


def main() -> None:
    """Escribe el archivo. No abre la base ni levanta la API: solo mira las rutas."""
    ARCHIVO_ESQUEMA.write_text(
        esquema_de(crear_api(contexto_de_escritorio(), token="")), encoding="utf-8", newline="\n"
    )
    print(f"Esquema escrito en {ARCHIVO_ESQUEMA}")


if __name__ == "__main__":
    main()
