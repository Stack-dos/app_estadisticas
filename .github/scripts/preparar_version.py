"""Prepara una versión: sube el número en los tres archivos que lo llevan y arma el borrador del changelog.

Uso, desde la raíz del repo (RUNBOOK, "Sacar una versión"):
    python .github/scripts/preparar_version.py 1.2.0             # lo que hace `make release`
    python .github/scripts/preparar_version.py 1.2.0 --borrador  # solo imprime el borrador (`make changelog`)

No hace commits, tags ni push: deja los cambios en la carpeta para revisarlos.
"""

import re
import subprocess
import sys
from datetime import date
from pathlib import Path

GIT_CLIFF = "git-cliff@2.14.2"
RE_VERSION = re.compile(r"\d+\.\d+\.\d+")


def numeros(version: str) -> tuple[int, ...]:
    """ "1.10.0" -> (1, 10, 0), para comparar versiones como números y no como texto."""
    return tuple(int(n) for n in version.split("."))


def ultima_publicada(tags: list[str]) -> str:
    """La versión más alta entre los tags vX.Y.Z; los pre-release (v1.0.0-rc.1) no cuentan."""
    versiones = [t[1:] for t in tags if t.startswith("v") and RE_VERSION.fullmatch(t[1:])]
    if not versiones:
        raise SystemExit("No hay ningún tag vX.Y.Z: traelos con `git fetch --tags`")
    return max(versiones, key=numeros)


def reemplazar_version(texto: str, clave: str, version: str) -> str:
    """Cambia la única línea `clave = "X.Y.Z"` del texto."""
    nuevo, cantidad = re.subn(rf'(?m)^{clave} = "[^"]*"', f'{clave} = "{version}"', texto)
    if cantidad != 1:
        raise SystemExit(f'Se esperaba una sola línea `{clave} = "..."` y hay {cantidad}')
    return nuevo


def insertar_seccion(changelog: str, seccion: str, version: str) -> str:
    """Pone la sección nueva arriba de la versión más reciente."""
    if f"## [{version}]" in changelog:
        raise SystemExit(f"CHANGELOG.md ya tiene la sección ## [{version}]")
    lugar = changelog.find("## [")
    if lugar == -1:
        raise SystemExit("CHANGELOG.md no tiene ninguna sección `## [X.Y.Z]`")
    return f"{changelog[:lugar]}{seccion.strip()}\n\n{changelog[lugar:]}"


def correr(*args: str) -> str:
    return subprocess.run(args, check=True, stdout=subprocess.PIPE, encoding="utf-8").stdout


def borrador(version: str, anterior: str) -> str:
    """Los commits desde la última versión, agrupados por git-cliff.

    Va con el rango explícito y no con --unreleased: el tag queda en el merge commit de main, que no está en la
    historia de develop, y git-cliff volvería a listar versiones ya publicadas.
    """
    texto = correr("uvx", GIT_CLIFF, "--tag", f"v{version}", f"v{anterior}..HEAD").strip()
    return texto or f"## [{version}] - {date.today().isoformat()}"


def escribir(ruta: Path, texto: str) -> None:
    ruta.write_text(texto, encoding="utf-8", newline="\n")


def main(args: list[str]) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # la consola de Windows usa cp1252
    solo_borrador = "--borrador" in args
    versiones = [a for a in args if a != "--borrador"]
    if len(versiones) != 1 or not RE_VERSION.fullmatch(versiones[0]):
        raise SystemExit("Falta la versión, con la forma X.Y.Z. Ejemplo: make release VERSION=1.2.0")
    version = versiones[0]
    anterior = ultima_publicada(correr("git", "tag", "--list", "v*").split())
    if numeros(version) <= numeros(anterior):
        raise SystemExit(f"La versión {version} no es mayor que la última publicada ({anterior})")

    seccion = borrador(version, anterior)
    if solo_borrador:
        print(seccion)
        return

    # Primero se arma todo y después se escribe: si algo no cierra, no queda un archivo cambiado y otro no
    cambios = {
        Path("pyproject.toml"): lambda t: reemplazar_version(t, "version", version),
        Path("src/config/version.py"): lambda t: reemplazar_version(t, "VERSION", version),
        Path("CHANGELOG.md"): lambda t: insertar_seccion(t, seccion, version),
    }
    nuevos = {ruta: cambiar(ruta.read_text(encoding="utf-8")) for ruta, cambiar in cambios.items()}
    for ruta, texto in nuevos.items():
        escribir(ruta, texto)
    correr("uv", "lock")
    print(f"Lista la {version} (la anterior es la {anterior}). Falta reescribir su sección de CHANGELOG.md.")


if __name__ == "__main__":
    main(sys.argv[1:])
