"""Tests de la pantalla "Importar planilla" (US-217) sin ventana: con mocks y un flujo completo sobre SQLite."""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import flet as ft
import pytest
from ayudantes_flet import boton, campo, casilla, controles, desplegable, por_clave, textos

from aplicacion.casos_uso.cargar_partido import CargarPartidoUseCase
from aplicacion.casos_uso.crear_categoria import CrearCategoriaUseCase
from aplicacion.casos_uso.crear_competencia import CrearCompetenciaUseCase
from aplicacion.casos_uso.importar_lista_buena_fe import ImportarListaBuenaFeUseCase
from aplicacion.casos_uso.importar_planilla_partido import ImportarPlanillaPartidoUseCase
from aplicacion.casos_uso.listar_categorias import ListarCategoriasUseCase
from aplicacion.casos_uso.listar_competencias import ListarCompetenciasUseCase
from aplicacion.dtos.auth_dto import UsuarioDTO
from aplicacion.dtos.categoria_dto import CategoriaDTO, CrearCategoriaDTO
from aplicacion.dtos.competencia_dto import CompetenciaDTO, CrearCompetenciaDTO
from aplicacion.dtos.ingest_dto import (
    IngestReportDTO,
    PreviewImportacionListaDTO,
    PreviewImportacionPartidoDTO,
    ResultadoImportacionListaDTO,
)
from aplicacion.dtos.partido_dto import CuartoDTO
from aplicacion.servicios.sesion_almacen import SesionAlmacen
from aplicacion.servicios.session_manager import SessionManager
from dominio.exceptions import DatoInvalidoError, PartidoYaCargadoError
from infraestructura.ingest.lectores import LECTORES_PLANILLA, leer_planilla
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.repositorios.sqlite_club_repositorio import SqliteClubRepositorio
from infraestructura.repositorios.sqlite_competencia_repositorio import SqliteCompetenciaRepositorio
from infraestructura.repositorios.sqlite_jugador_repositorio import SqliteJugadorRepositorio
from infraestructura.repositorios.sqlite_partido_repositorio import SqlitePartidoRepositorio
from infraestructura.ui.flet.components.puntos_por_cuarto import clave_casillero_cuarto
from infraestructura.ui.flet.components.vista_previa_planilla import (
    TEXTO_BOTON_CONFIRMAR_PLANILLA,
    TEXTO_BOTON_DESCARTAR_PLANILLA,
)
from infraestructura.ui.flet.screens.import_screen import (
    PANEL_REVISION,
    TEXTO_BOTON_ELEGIR,
    TEXTO_INVERTIR,
    crear_import_view,
    extensiones_planilla,
    pares_cuartos,
)

FIXTURES = Path(__file__).parent.parent / "integration" / "fixtures"
FIXTURE_EXCEL = FIXTURES / "planilla_partido_anonima.xlsx"
FIXTURE_PDF = FIXTURES / "planilla_partido_anonima.pdf"
PLANILLA = leer_planilla(FIXTURE_EXCEL)
ASOCIACION = CompetenciaDTO(idCompetencia=10, nombre="Asociación", anio=2026, tipo="ASOCIATIVO")
U13MX = CategoriaDTO(idCategoria=2, nombre="U13MX")
CAMPO_FECHA = "Fecha (AAAA-MM-DD)"


def lado(nombre_club: str) -> PreviewImportacionListaDTO:
    return PreviewImportacionListaDTO(nombre_club, None, 10, 2, True, True, True, (), (), (), ())


def resultado_lista(nombre_club: str, n: int) -> ResultadoImportacionListaDTO:
    return ResultadoImportacionListaDTO(1, nombre_club, 1, 1, True, True, True, (), (), (), (), (), tuple(range(n)))


PREVIEW = PreviewImportacionPartidoDTO(lado(PLANILLA.local.club), lado(PLANILLA.visitante.club), (), False)


@pytest.fixture
def page():
    return MagicMock(spec=ft.Page)


@pytest.fixture
def sesion():
    sesion = SessionManager(MagicMock(spec=SesionAlmacen))
    sesion.iniciar_sesion(UsuarioDTO(idUsuario=1, nombre="Profesor", email="profe@test.com"))
    return sesion  # sin club activo: la pantalla no lo pide


@pytest.fixture
def mocks():
    importar = MagicMock(spec=ImportarPlanillaPartidoUseCase)
    importar.preview.return_value = PREVIEW
    selector = MagicMock(spec=ft.FilePicker)
    selector.pick_files = AsyncMock(
        return_value=[ft.FilePickerFile(id=1, name="p.xlsx", size=1, path=str(FIXTURE_EXCEL))]
    )
    return {
        "importar": importar,
        "listar_comp": MagicMock(spec=ListarCompetenciasUseCase, **{"ejecutar.return_value": [ASOCIACION]}),
        "listar_cat": MagicMock(spec=ListarCategoriasUseCase, **{"ejecutar.return_value": [U13MX]}),
        "selector": selector,
    }


@pytest.fixture
def armar(page, mocks, sesion):
    return lambda: crear_import_view(
        page, mocks["importar"], mocks["listar_comp"], mocks["listar_cat"], sesion, selector_archivo=mocks["selector"]
    )


def elegir(vista: ft.View) -> None:
    asyncio.run(boton(vista, TEXTO_BOTON_ELEGIR).on_click())


def errores(vista: ft.View) -> list[str]:
    return [c.value for c in controles(vista) if isinstance(c, ft.Text) and c.color == ft.Colors.ERROR and c.value]


def revisando(vista: ft.View) -> bool:
    return bool(por_clave(vista, PANEL_REVISION).visible)


def test_el_selector_filtra_por_las_extensiones_de_leer_planilla_y_va_en_los_servicios_de_la_vista(armar, mocks):
    vista = armar()
    elegir(vista)

    assert extensiones_planilla() == [ext.lstrip(".") for ext in LECTORES_PLANILLA]
    mocks["selector"].pick_files.assert_awaited_once_with(
        dialog_title="Importar planilla de partido",
        file_type=ft.FilePickerFileType.CUSTOM,
        allowed_extensions=extensiones_planilla(),
        allow_multiple=False,
    )
    assert mocks["selector"] in vista.services


def test_sin_selector_inyectado_crea_uno_sin_key(armar, mocks):
    mocks["selector"] = None

    [selector] = armar().services

    assert isinstance(selector, ft.FilePicker)
    assert selector.key is None


def test_cancelar_el_selector_no_abre_nada(armar, mocks):
    mocks["selector"].pick_files = AsyncMock(return_value=[])
    vista = armar()
    elegir(vista)

    assert not revisando(vista)
    mocks["importar"].preview.assert_not_called()


def test_al_elegir_el_archivo_sugiere_el_destino_y_muestra_la_vista_previa_sin_fecha(armar, mocks):
    vista = armar()
    elegir(vista)

    assert revisando(vista)
    assert desplegable(vista, "Competencia").value == "10"
    assert desplegable(vista, "Categoría").value == "2"
    mocks["importar"].preview.assert_called_once_with(PLANILLA, 10, 2, fecha=None, invertir=False)
    assert any("todavía no se guardó nada" in t for t in textos(vista))


def test_cargar_la_fecha_o_invertir_vuelve_a_pedir_la_vista_previa(armar, mocks):
    vista = armar()
    elegir(vista)

    fecha = campo(vista, CAMPO_FECHA)
    fecha.value = "2026-05-1"  # a medio escribir: se revisa sin fecha
    fecha.on_blur()
    fecha.value = "2026-05-10"
    fecha.on_blur()
    invertir = casilla(vista, TEXTO_INVERTIR)
    invertir.value = True
    invertir.on_change()

    llamadas = [(c.kwargs["fecha"], c.kwargs["invertir"]) for c in mocks["importar"].preview.call_args_list]
    assert llamadas == [(None, False), (None, False), ("2026-05-10", False), ("2026-05-10", True)]


def test_confirmar_sin_fecha_avisa_y_no_guarda(armar, mocks):
    vista = armar()
    elegir(vista)

    boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).on_click()

    assert errores(vista) == ["Indicá la fecha del partido: la planilla no la trae."]
    mocks["importar"].confirmar.assert_not_called()


def test_confirmar_envia_lo_elegido_con_los_cuartos_y_muestra_el_resumen(armar, mocks):
    mocks["importar"].confirmar.return_value = IngestReportDTO(
        7, resultado_lista("AROMOS", 12), resultado_lista("RIBERA", 12), 0
    )
    vista = armar()
    elegir(vista)
    campo(vista, CAMPO_FECHA).value = "2026-05-10"
    for rol, puntos in (("local", "10"), ("visitante", "15")):
        casillero = por_clave(vista, clave_casillero_cuarto(rol, 1))
        assert isinstance(casillero, ft.TextField)
        casillero.value = puntos

    boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).on_click()

    mocks["importar"].confirmar.assert_called_once_with(
        PLANILLA,
        10,
        2,
        "2026-05-10",
        invertir=False,
        resoluciones_local={},
        resoluciones_visitante={},
        cuartos=[(10, 15)],
    )
    assert not revisando(vista)
    assert "Partido importado: AROMOS vs RIBERA, 2026-05-10. 24 jugadores: 0 nuevos y 24 que ya estaban." in textos(
        vista
    )


@pytest.mark.parametrize(
    "error",
    [
        PartidoYaCargadoError("El partido A vs B del 2026-05-10 ya está cargado en esa competencia y categoría."),
        DatoInvalidoError("La planilla no coincide con su fila TOTALES y no se importa (A, columna puntos)."),
    ],
)
def test_un_rechazo_al_confirmar_se_muestra_y_deja_la_revision_abierta(armar, mocks, error):
    mocks["importar"].confirmar.side_effect = error
    vista = armar()
    elegir(vista)
    campo(vista, CAMPO_FECHA).value = "2026-05-10"

    boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).on_click()

    assert errores(vista) == [str(error)]
    assert revisando(vista)


def test_error_de_formato_se_muestra_sin_traceback(armar, mocks, tmp_path):
    roto = tmp_path / "roto.xlsx"
    roto.write_bytes(b"no es un excel")
    mocks["selector"].pick_files = AsyncMock(return_value=[ft.FilePickerFile(id=1, name="r", size=1, path=str(roto))])
    vista = armar()
    elegir(vista)

    [mensaje] = errores(vista)
    assert "Traceback" not in mensaje
    assert not revisando(vista)


def test_sin_competencias_pide_crear_una(armar, mocks):
    mocks["listar_comp"].ejecutar.return_value = []
    vista = armar()
    elegir(vista)

    assert errores(vista) == ["Creá al menos una competencia y una categoría antes de importar una planilla."]


def test_descartar_vuelve_al_inicio_sin_guardar(armar, mocks):
    vista = armar()
    elegir(vista)

    boton(vista, TEXTO_BOTON_DESCARTAR_PLANILLA).on_click()

    assert not revisando(vista)
    mocks["importar"].confirmar.assert_not_called()


def test_pares_cuartos_exige_los_dos_equipos_en_cada_periodo():
    assert pares_cuartos([]) == []
    assert pares_cuartos([CuartoDTO(1, 1, 10), CuartoDTO(2, 1, 12)]) == [(10, 12)]
    with pytest.raises(DatoInvalidoError, match="Q2"):
        pares_cuartos([CuartoDTO(1, 1, 10), CuartoDTO(2, 1, 12), CuartoDTO(1, 2, 8)])
    with pytest.raises(DatoInvalidoError, match="Q1"):
        pares_cuartos([CuartoDTO(1, 2, 8), CuartoDTO(2, 2, 9)])


def test_flujo_completo_importar_el_excel_y_rechazar_el_pdf_del_mismo_partido(db_conexion_sin_seed, page, sesion):
    """Testing minimo de la US-217, automatizado: el segundo archivo del mismo partido se rechaza como duplicado."""
    conn = db_conexion_sin_seed
    repo_club, repo_comp = SqliteClubRepositorio(conn), SqliteCompetenciaRepositorio(conn)
    repo_jug, repo_partido = SqliteJugadorRepositorio(conn), SqlitePartidoRepositorio(conn)
    uow = SqliteUnidadDeTrabajo(conn)
    CrearCategoriaUseCase(repo_comp, unidad_de_trabajo=uow).ejecutar(CrearCategoriaDTO(nombre="U13MX"))
    CrearCompetenciaUseCase(repo_comp, unidad_de_trabajo=uow).ejecutar(
        CrearCompetenciaDTO(nombre="Asociación", anio=2026, idCategorias=[])
    )
    uc = ImportarPlanillaPartidoUseCase(
        ImportarListaBuenaFeUseCase(repo_club, repo_comp, repo_jug, uow),
        CargarPartidoUseCase(repo_partido, repo_comp, repo_jug, repo_club, uow),
        repo_partido,
        uow,
    )
    selector = MagicMock(spec=ft.FilePicker)
    vista = crear_import_view(
        page,
        uc,
        ListarCompetenciasUseCase(repo_comp),
        ListarCategoriasUseCase(repo_comp),
        sesion,
        selector_archivo=selector,
    )

    def importar(ruta: Path) -> None:
        selector.pick_files = AsyncMock(return_value=[ft.FilePickerFile(id=1, name=ruta.name, size=1, path=str(ruta))])
        elegir(vista)
        fecha = campo(vista, CAMPO_FECHA)
        fecha.value = "2026-05-10"
        fecha.on_blur()

    importar(FIXTURE_EXCEL)
    boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).on_click()
    assert any(t.startswith("Partido importado:") for t in textos(vista))

    importar(FIXTURE_PDF)
    assert "Este partido ya está cargado: mismos clubes, fecha, competencia y categoría." in textos(vista)
    assert boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).disabled is True
    assert conn.execute("SELECT COUNT(*) FROM partido").fetchone()[0] == 1
