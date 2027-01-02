"""`make app_copia`: abre la aplicacion completa sobre una copia de tus datos, para probar sin tocar los reales.

La copia se rehace en cada corrida. Lo que cargues, edites o borres queda ahi y se pierde en la siguiente.
"""

import os
import shutil
import sys
import tempfile
from pathlib import Path

REALES = Path.home() / ".statspro"
COPIA = Path(tempfile.gettempdir()) / "statspro-prueba"

shutil.rmtree(COPIA, ignore_errors=True)
if COPIA.exists():
    raise SystemExit(f"No se pudo rehacer la copia: cerrá la StatsPro de prueba que quedó abierta.\n{COPIA}")
if REALES.is_dir():
    shutil.copytree(REALES, COPIA, ignore=shutil.ignore_patterns("logs", "backups"))
# Antes de importar la app: `config/rutas.py` arma sus rutas al cargarse
os.environ["STATSPRO_DATOS"] = str(COPIA)
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from main import main  # noqa: E402

print(f"Datos de prueba: {COPIA}\nTus datos reales no se tocan: {REALES}")
main()
