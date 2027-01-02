"""Importar listas y planillas por HTTP con los archivos anonimizados (US-236)."""

from pathlib import Path

import pytest

import infraestructura.api.archivos as archivos

FIXTURES = Path(__file__).parent / "fixtures"
PLANILLA = "planilla_partido_anonima"
LISTADO = "listado_jugadores_anonimo"


@pytest.fixture
def api(api_con_sesion):
    return api_con_sesion


@pytest.fixture
def destino(api) -> dict[str, int]:
    categoria = api.post("/api/categorias", json={"nombre": "U13 Mixto"}).json()["idCategoria"]
    datos = {"nombre": "Asociación", "anio": 2026, "idCategorias": []}
    competencia = api.post("/api/competencias", json=datos).json()["idCompetencia"]
    return {"idCategoria": categoria, "idCompetencia": competencia}


def _subir(api, que: str, nombre: str, contenido: bytes | None = None):
    contenido = (FIXTURES / nombre).read_bytes() if contenido is None else contenido
    return api.post(f"/api/importacion/{que}/lectura", files={"archivo": (nombre, contenido)})


@pytest.fixture
def planilla(api) -> dict:
    return _subir(api, "planillas", f"{PLANILLA}.xlsx").json()["planilla"]


# --- Archivos


@pytest.mark.parametrize(("que", "nombre"), [("planillas", PLANILLA), ("listas", LISTADO)])
def test_el_excel_y_el_pdf_se_leen_igual(api, que, nombre):
    excel, pdf = _subir(api, que, f"{nombre}.xlsx"), _subir(api, que, f"{nombre}.pdf")

    assert excel.status_code == pdf.status_code == 200

    # El listado viene en otro orden en cada formato; la planilla no, pero solo el PDF marca a los titulares (US-233)
    def ordenado(respuesta) -> dict:
        cuerpo = respuesta.json()
        if que == "planillas":
            for lado in ("local", "visitante"):
                for jugador in cuerpo["planilla"][lado]["jugadores"]:
                    del jugador["titular"]
        return cuerpo | {"nombres": sorted(cuerpo.get("nombres", []))}

    assert ordenado(excel) == ordenado(pdf)


def test_una_extension_que_no_se_acepta_da_422(api):
    respuesta = _subir(api, "planillas", "notas.txt", b"hola")

    assert (respuesta.status_code, respuesta.json()["codigo"]) == (422, "FormatoArchivoInvalidoError")
    assert "'notas.txt'" in respuesta.json()["mensaje"]


def test_un_archivo_roto_se_nombra_como_lo_llamo_el_usuario(api):
    respuesta = _subir(api, "planillas", "../../fecha 3.xlsx", b"esto no es un excel")

    assert respuesta.status_code == 422
    assert respuesta.json()["mensaje"] == "No se pudo abrir 'fecha 3.xlsx' como un archivo de Excel."


def test_un_archivo_demasiado_grande_da_422(api, monkeypatch):
    monkeypatch.setattr(archivos, "TAMANIO_MAXIMO", 100)

    respuesta = _subir(api, "planillas", f"{PLANILLA}.xlsx")

    assert respuesta.status_code == 422
    assert "demasiado grande" in respuesta.json()["mensaje"]


def test_no_queda_ninguna_copia_del_archivo(api, monkeypatch, tmp_path):
    temporal = tmp_path / "temporal"
    temporal.mkdir()
    monkeypatch.setattr(archivos.tempfile, "tempdir", str(temporal))

    assert _subir(api, "planillas", f"{PLANILLA}.pdf").status_code == 200
    assert _subir(api, "planillas", "rota.pdf", b"nada").status_code == 422
    assert list(temporal.iterdir()) == []


# --- Planillas


def test_importar_una_planilla_de_punta_a_punta(api, destino, planilla):
    pedido = {"planilla": planilla, "fecha": "2026-05-10", **destino}

    previa = api.post("/api/importacion/planillas/vista-previa", json=pedido).json()
    assert (previa["local"]["creara_club"], previa["ya_cargado"], previa["diferencias"]) == (True, False, [])
    assert api.get("/api/partidos").json() == []  # la vista previa no guarda

    importada = api.post("/api/importacion/planillas", json=pedido)
    assert importada.status_code == 201, importada.text
    boxscore = api.get(f"/api/partidos/{importada.json()['id_partido']}/boxscore").json()
    assert len(boxscore) == len(planilla["local"]["jugadores"]) + len(planilla["visitante"]["jugadores"])

    assert api.post("/api/importacion/planillas/vista-previa", json=pedido).json()["ya_cargado"] is True
    repetida = api.post("/api/importacion/planillas", json=pedido)
    assert (repetida.status_code, repetida.json()["codigo"]) == (409, "PartidoYaCargadoError")


def test_una_planilla_que_no_coincide_con_totales_se_rechaza_o_se_recalcula(api, destino, planilla):
    planilla["local"]["totales"]["asistencias"] += 1
    pedido = {"planilla": planilla, "fecha": "2026-05-10", **destino}

    rechazada = api.post("/api/importacion/planillas", json=pedido)
    assert (rechazada.status_code, rechazada.json()["codigo"]) == (422, "DatoInvalidoError")
    assert api.get("/api/clubes").json() == []

    recalculada = api.post("/api/importacion/planillas/recalculo", json=planilla).json()
    assert api.post("/api/importacion/planillas", json={**pedido, "planilla": recalculada}).status_code == 201


def test_encontrar_el_mismo_partido_dos_veces_en_una_tanda(api, planilla):
    otra = _subir(api, "planillas", "planilla_partido_cabb_2024_anonima.xlsx").json()["planilla"]
    pdf = _subir(api, "planillas", f"{PLANILLA}.pdf").json()["planilla"]

    assert api.post("/api/importacion/planillas/repetidas", json=[planilla, otra, pdf]).json() == [None, None, 0]


# --- Listas


def test_importar_una_lista_resolviendo_un_jugador_ambiguo(api, destino):
    listado = _subir(api, "listas", f"{LISTADO}.xlsx").json()
    club = api.post("/api/clubes", json={"nombre": "Atenas"}).json()["idClub"]
    apellido, nombre = (parte.strip() for parte in listado["nombres"][0].split(","))
    homonimos = []
    for _ in range(2):
        id_jugador = api.post("/api/jugadores", json={"nombre": nombre, "apellido": apellido}).json()["id"]
        api.post(f"/api/jugadores/{id_jugador}/vinculo", json={"idClub": club, "fechaDesde": "2026-01-01"})
        homonimos.append(id_jugador)
    pedido = {"listado": listado, "idClub": club, "fecha_presentacion": "2026-03-01", **destino}

    [ambiguo] = api.post("/api/importacion/listas/vista-previa", json=pedido).json()["ambiguos"]
    sin_resolver = api.post("/api/importacion/listas", json=pedido)
    assert (sin_resolver.status_code, sin_resolver.json()["codigo"]) == (422, "DatoInvalidoError")

    # En JSON las claves de un objeto son texto: "0" tiene que llegar al caso de uso como el numero 0
    resuelto = api.post(
        "/api/importacion/listas", json={**pedido, "resoluciones": {str(ambiguo["indice"]): homonimos[1]}}
    )

    assert resuelto.status_code == 201, resuelto.text
    lista = api.get(f"/api/inscripciones/{resuelto.json()['id_inscripcion']}/jugadores").json()
    assert len(lista) == len(listado["nombres"])
    assert homonimos[1] in {j["id"] for j in lista}
    assert homonimos[0] not in {j["id"] for j in lista}
