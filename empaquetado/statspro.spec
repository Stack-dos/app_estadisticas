# Receta de PyInstaller: junta Python, el codigo y el front en una carpeta con el ejecutable StatsPro (US-242).
#
#   cd web && npm run build
#   uv run --group empaquetado pyinstaller empaquetado/statspro.spec --noconfirm     -> dist/StatsPro/
#
# Una carpeta ("onedir") y no un archivo unico: ese se descomprime en cada arranque y tarda mas de 3 s (NFR-5, US-235).
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules, copy_metadata

RAIZ = Path(SPECPATH).parent
FRONT = RAIZ / "web" / "out"
SQL = Path("infraestructura", "persistencia", "sql")
if not (FRONT / "index.html").is_file():
    raise SystemExit("Falta compilar el front: cd web && npm run build")

analisis = Analysis(
    [str(RAIZ / "src" / "main.py")],
    pathex=[str(RAIZ / "src")],
    datas=[
        (str(FRONT), "front"),  # config/rutas.py lo busca ahi
        (str(RAIZ / "src" / SQL), str(SQL)),
        *copy_metadata("yoyo-migrations"),  # sin esto yoyo no encuentra como hablar con SQLite (spike, problema 1)
    ],
    # PyGObject los busca por nombre al correr y PyInstaller no los ve. Sin ellos la ventana de Linux queda vacia
    hiddenimports=collect_submodules("gi.overrides") if sys.platform == "linux" else [],
    excludes=["flet", "flet_desktop", "tkinter"],
)
if sys.platform == "linux":
    # GTK y WebKit los pone el sistema (son dependencias del .deb). WebKit arranca otros programas que estan en /usr/lib
    # y tienen que ser de su misma version: una copia nuestra no anda en otra distribucion.
    def del_sistema(origen):
        return origen.startswith(("/usr/lib/", "/lib/", "/usr/share/")) and "/python3" not in origen

    analisis.binaries = [b for b in analisis.binaries if not del_sistema(b[1])]
    analisis.datas = [d for d in analisis.datas if not del_sistema(d[1]) and not d[0].startswith("gi_typelibs")]

ejecutable = EXE(
    PYZ(analisis.pure),
    analisis.scripts,
    exclude_binaries=True,
    name="StatsPro",
    icon=str(RAIZ / "empaquetado" / "windows" / "statspro.ico"),
    console=False,
)
COLLECT(ejecutable, analisis.binaries, analisis.datas, name="StatsPro")
