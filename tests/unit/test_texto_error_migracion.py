"""F11: el mensaje de una migracion fallida no promete que los datos quedaron intactos y dice donde esta la copia."""

from pathlib import Path

import config.rutas as r
from infraestructura.persistencia.migraciones import MigracionError
from infraestructura.ui.flet.app import texto_error_migracion


def test_con_copia_muestra_la_ruta_y_no_promete_nada():
    copia = Path("backups") / "antes-de-migrar-20261220-120000-000000.db"

    texto = texto_error_migracion(MigracionError("No se pudo migrar la base de datos: x", copia=copia))

    assert str(copia) in texto
    assert "no fueron modificados" not in texto
    assert r.APP_LOG_FILE in texto


def test_sin_copia_no_habla_de_copia():
    texto = texto_error_migracion(MigracionError("La base fue migrada por una version mas nueva"))

    assert "copia" not in texto
    assert "no fueron modificados" not in texto
    assert "version mas nueva" in texto
