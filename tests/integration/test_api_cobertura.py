"""AC1 de la US-236: cada caso de uso de la GUI se puede llamar desde algun endpoint."""

import re
from dataclasses import fields
from pathlib import Path

import infraestructura.api.rutas as rutas
from infraestructura.composicion import Dependencias

# No tiene endpoint propio: es una pieza de `agregar_jugadores_lista_uc`, y ninguna pantalla lo llama
SOLO_INTERNOS = {"agregar_jugador_lista_uc"}


def test_todos_los_casos_de_uso_tienen_su_endpoint():
    carpeta = Path(next(iter(rutas.__path__)))
    usados = set(re.findall(r"deps\.(\w+_uc)\b", "".join(f.read_text(encoding="utf-8") for f in carpeta.glob("*.py"))))

    assert usados == {c.name for c in fields(Dependencias) if c.name.endswith("_uc")} - SOLO_INTERNOS
