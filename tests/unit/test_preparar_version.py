"""Tests de .github/scripts/preparar_version.py (`make release`), sin llamar a git, uv ni git-cliff."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / ".github" / "scripts"))

import preparar_version as pv


def test_ultima_publicada_compara_numeros_y_saltea_los_pre_release():
    assert pv.ultima_publicada(["v1.9.0", "v1.10.0", "v2.0.0-rc.1", "vieja"]) == "1.10.0"


def test_ultima_publicada_sin_tags_corta():
    with pytest.raises(SystemExit, match="fetch --tags"):
        pv.ultima_publicada([])


def test_reemplazar_version_no_toca_otras_claves():
    texto = 'version = "1.1.0"\npython_version = "3.12"\n'
    assert pv.reemplazar_version(texto, "version", "1.2.0") == 'version = "1.2.0"\npython_version = "3.12"\n'


@pytest.mark.parametrize("texto", ["", 'version = "1"\nversion = "2"\n'])
def test_reemplazar_version_exige_una_sola_linea(texto):
    with pytest.raises(SystemExit):
        pv.reemplazar_version(texto, "version", "1.2.0")


def test_insertar_seccion_va_arriba_de_la_anterior():
    resultado = pv.insertar_seccion("# Changelog\n\nIntro\n\n## [1.1.0]\n\nA\n", "\n## [1.2.0]\n\nB\n", "1.2.0")
    assert resultado == "# Changelog\n\nIntro\n\n## [1.2.0]\n\nB\n\n## [1.1.0]\n\nA\n"


def test_insertar_seccion_repetida_corta():
    with pytest.raises(SystemExit, match="ya tiene"):
        pv.insertar_seccion("## [1.2.0]\n", "## [1.2.0]\n", "1.2.0")


@pytest.mark.parametrize("args", [[], ["1.2"], ["v1.2.0"], ["1.2.0", "1.3.0"]])
def test_main_exige_una_version_valida(args):
    with pytest.raises(SystemExit, match=r"X\.Y\.Z"):
        pv.main(args)


@pytest.mark.parametrize("version", ["1.1.0", "1.0.9"])
def test_main_no_acepta_una_version_ya_superada(version, monkeypatch):
    monkeypatch.setattr(pv, "correr", lambda *_: "v1.0.0\nv1.1.0\n")
    with pytest.raises(SystemExit, match="no es mayor"):
        pv.main([version])
