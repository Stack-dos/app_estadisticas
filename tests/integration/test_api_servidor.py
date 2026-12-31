"""El servidor local de verdad: un puerto, uvicorn en su hilo y pedidos por la red de la PC (US-236)."""

import json
import socket
import urllib.error
import urllib.request

import pytest

import infraestructura.api.contexto as contexto_api
from infraestructura.api.app import crear_api
from infraestructura.api.servidor import HOST, ServidorLocal, ServidorNoArrancoError, generar_token
from infraestructura.persistencia.migraciones import MigracionError


def _pedir(url: str, token: str) -> dict[str, object]:
    pedido = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})  # noqa: S310
    with urllib.request.urlopen(pedido, timeout=5) as respuesta:  # noqa: S310
        return json.load(respuesta)


def test_atiende_solo_en_esta_pc_exige_el_token_y_al_salir_se_cierra(api):
    token = generar_token()
    with ServidorLocal(crear_api(api.app.state.contexto, token)) as servidor:
        assert servidor._socket.getsockname()[0] == HOST == "127.0.0.1"
        assert "version" in _pedir(f"{servidor.url}/api/version", token)
        with pytest.raises(urllib.error.HTTPError, match="401"):
            _pedir(f"{servidor.url}/api/version", "otro")
        puerto = int(servidor.url.rsplit(":", 1)[1])

    with socket.socket() as cliente:
        assert cliente.connect_ex((HOST, puerto)) != 0


def test_si_la_migracion_falla_avisa_con_la_causa_y_no_se_cuelga(api, monkeypatch, caplog):
    def fallar(_self) -> None:
        raise MigracionError("migracion rota")

    monkeypatch.setattr(contexto_api.SQLiteManager, "inicializar_schema", fallar)

    with (
        pytest.raises(ServidorNoArrancoError) as error,
        ServidorLocal(crear_api(api.app.state.contexto, "t"), espera=10),
    ):
        pytest.fail("no tendria que haber arrancado")

    assert isinstance(error.value.__cause__, MigracionError)
    assert "migracion rota" in caplog.text


def test_dos_arranques_tienen_tokens_distintos_y_largos():
    primero, segundo = generar_token(), generar_token()
    assert primero != segundo
    assert len(primero) >= 43  # 32 bytes en base64
