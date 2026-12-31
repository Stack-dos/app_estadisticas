"""Version y aviso de version nueva por HTTP, sin salir a la red (US-236)."""

from dataclasses import replace

import pytest

from aplicacion.casos_uso.buscar_actualizacion import BuscarActualizacionUseCase
from aplicacion.casos_uso.omitir_version import OmitirVersionUseCase
from aplicacion.dtos.version_dto import VersionPublicadaDTO
from config.version import VERSION
from infraestructura.api.contexto import AvisoVersion
from infraestructura.persistencia.json_estado_aviso_almacen import JsonEstadoAvisoAlmacen


class _Github:
    """Hace de la fuente de versiones: siempre hay una nueva."""

    def ultima_version_publicada(self) -> VersionPublicadaDTO:
        return VersionPublicadaDTO(tag="v99.0.0", url="https://ejemplo/v99.0.0")


@pytest.fixture
def api_con_aviso(api, tmp_path):
    almacen = JsonEstadoAvisoAlmacen(tmp_path / "aviso.json")
    aviso = AvisoVersion(BuscarActualizacionUseCase(_Github(), almacen, VERSION), OmitirVersionUseCase(almacen))
    api.app.state.contexto = replace(api.app.state.contexto, aviso_version=aviso)
    return api, almacen


def test_ver_version(api):
    assert api.get("/api/version").json() == {"version": VERSION}


def test_avisa_la_version_nueva_una_vez_por_dia(api_con_aviso):
    api, _ = api_con_aviso

    assert api.get("/api/version/nueva").json() == {"tag": "v99.0.0", "url": "https://ejemplo/v99.0.0"}
    assert api.get("/api/version/nueva").json() is None


def test_omitir_una_version_la_recuerda(api_con_aviso):
    api, almacen = api_con_aviso

    assert api.post("/api/version/omitida", json={"tag": "v99.0.0"}).status_code == 204
    assert almacen.cargar().tag_omitido == "v99.0.0"


def test_con_el_aviso_desactivado_no_busca_nada(api):
    assert api.get("/api/version/nueva").json() is None
    assert api.post("/api/version/omitida", json={"tag": "v99.0.0"}).status_code == 204
