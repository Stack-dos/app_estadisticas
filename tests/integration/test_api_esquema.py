"""El contrato que usa el front esta al dia con la API (US-237)."""

import json

from infraestructura.api.exportar_esquema import ARCHIVO_ESQUEMA, esquema_de


def test_el_esquema_del_front_esta_al_dia(api):
    guardado = json.loads(ARCHIVO_ESQUEMA.read_text(encoding="utf-8"))

    assert guardado == json.loads(esquema_de(api.app)), "Cambió la API: corré `make tipos_api` y subí los archivos."


def test_el_esquema_no_lleva_la_version(api):
    assert json.loads(esquema_de(api.app))["info"]["version"] == "-"
