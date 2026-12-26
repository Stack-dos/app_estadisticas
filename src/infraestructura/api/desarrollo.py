"""Levanta la API y el front juntos, para desarrollar (US-237): `make web`.

    navegador ── localhost:3000 ──▶ next dev ── /api/* ──▶ API local (puerto al azar)

`next dev` le reenvia a la API lo que empieza con `/api` (ver `web/next.config.ts`). El navegador ve una sola direccion,
igual que en la app instalada, y no hace falta configurar CORS.
"""

import os
import shutil
import subprocess
from pathlib import Path

from infraestructura.api.app import crear_api
from infraestructura.api.servidor import ServidorLocal, contexto_de_escritorio, generar_token

CARPETA_WEB = Path(__file__).resolve().parents[3] / "web"
HOST_WEB = "localhost"  # sin esto, `next dev` atiende a toda la red
PUERTO_WEB = 3000
VAR_URL_API = "STATSPRO_API_URL"


def url_de_entrada(base: str, token: str) -> str:
    """La direccion que abre la ventana. El token va despues del `#`: el navegador nunca manda esa parte al servidor."""
    return f"{base}/#t={token}"


def main() -> None:
    """Bloquea hasta Ctrl+C. Usa la base real de `~/.statspro/`."""
    npm = shutil.which("npm")  # en Windows es npm.cmd: por el nombre solo, subprocess no lo encuentra
    if npm is None or not (CARPETA_WEB / "node_modules").is_dir():
        raise SystemExit("Falta preparar el front: instalá Node 24.15 o más nuevo y corré `cd web && npm ci`.")
    token = generar_token()
    with ServidorLocal(crear_api(contexto_de_escritorio(), token, con_docs=True)) as servidor:
        print(f"\nAbrí:  {url_de_entrada(f'http://{HOST_WEB}:{PUERTO_WEB}', token)}\nDocs:  {servidor.url}/docs\n")
        try:
            subprocess.run(  # noqa: S603 (comando fijo, sin datos de afuera)
                [npm, "run", "dev", "--", "--hostname", HOST_WEB, "--port", str(PUERTO_WEB)],
                cwd=CARPETA_WEB,
                env={**os.environ, VAR_URL_API: servidor.url},
                check=False,
            )
        except KeyboardInterrupt:
            print("Cerrando...")


if __name__ == "__main__":
    main()
