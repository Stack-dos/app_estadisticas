"""Tests de la pantalla "Importar planilla" (US-217 y la tanda de la US-207) sin ventana: con mocks y sobre SQLite."""

import asyncio
from dataclasses import replace
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, call

import flet as ft
import pytest
from ayudantes_flet import boton, campo, casilla, controles, desplegable, por_clave, textos

import infraestructura.ui.flet.screens.import_screen as pantalla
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
    CandidatoAmbiguoDTO,
    Diferencia,
    IngestReportDTO,
    JugadorAmbiguoImportacionDTO,
    PreviewImportacionListaDTO,
    PreviewImportacionPartidoDTO,
    ResultadoImportacionListaDTO,
)
from aplicacion.dtos.jugador_dto import JugadorDTO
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
from infraestructura.ui.flet.components.pagina import contenido_desplazable
from infraestructura.ui.flet.components.puntos_por_cuarto import clave_casillero_cuarto
from infraestructura.ui.flet.components.vista_previa_planilla import (
    TEXTO_BOTON_CONFIRMAR_PLANILLA,
    TEXTO_BOTON_DESCARTAR_PLANILLA,
)
from infraestructura.ui.flet.screens.import_screen import (
    ESTADO_AMBIGUOS,
    ESTADO_DESCARTADO,
    ESTADO_IMPORTADO,
    ESTADO_LISTO,
    ESTADO_RECHAZADO,
    ESTADO_REPETIDO,
    ESTADO_YA_CARGADO,
    PANEL_REVISION,
    SELECTORES_TANDA,
    TABLA_TANDA,
    TEXTO_BOTON_ELEGIR,
    TEXTO_BOTON_IMPORTAR_SELECCIONADOS,
    TEXTO_BOTON_RECALCULAR,
    TEXTO_BOTON_REVISAR,
    TEXTO_CONFIRMAR_RECALCULAR,
    TEXTO_INVERTIR,
    TEXTO_SELECCIONAR_LISTOS,
    aviso_totales_recalculados,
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
        dialog_title="Importar planillas de partido",
        file_type=ft.FilePickerFileType.CUSTOM,
        allowed_extensions=extensiones_planilla(),
        allow_multiple=True,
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
    # La primera vista previa clasifica el archivo en la tanda (US-207); la segunda es la de la revision
    assert mocks["importar"].preview.call_args_list == [
        call(PLANILLA, 10, 2),
        call(PLANILLA, 10, 2, fecha=None, invertir=False),
    ]
    assert any("todavía no se guardó nada" in t for t in textos(vista))


def test_revisar_lleva_el_scroll_al_principio(armar, page):
    vista = armar()
    elegir(vista)

    page.run_task.assert_called_with(contenido_desplazable(vista).scroll_to, offset=0)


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

    llamadas = [(c.kwargs["fecha"], c.kwargs["invertir"]) for c in mocks["importar"].preview.call_args_list[1:]]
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


def test_un_rechazo_al_confirmar_se_muestra_y_deja_la_revision_abierta(armar, mocks):
    error = DatoInvalidoError("La planilla no coincide con su fila TOTALES y no se importa (A, columna puntos).")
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


# ----------------------------------------------------------------------------- tanda de archivos (US-207)


def archivos(*rutas: Path) -> AsyncMock:
    return AsyncMock(
        return_value=[ft.FilePickerFile(id=i, name=r.name, size=1, path=str(r)) for i, r in enumerate(rutas)]
    )


def estados(vista: ft.View) -> list[tuple[str, str]]:
    """`(estado, detalle)` de cada archivo de la tabla de la tanda."""
    tabla = por_clave(vista, TABLA_TANDA)
    assert isinstance(tabla, ft.DataTable)
    return [(fila.cells[2].content.value, fila.cells[3].content.value) for fila in tabla.rows]


def revisar(vista: ft.View, n: int) -> None:
    [c for c in controles(vista) if isinstance(c, ft.TextButton) and c.content == TEXTO_BOTON_REVISAR][n].on_click()


def test_cada_archivo_aparece_con_su_estado_y_solo_los_pendientes_se_revisan(armar, mocks, tmp_path):
    roto = tmp_path / "roto.xlsx"
    roto.write_bytes(b"no es un excel")
    con_ambiguos = PreviewImportacionPartidoDTO(
        replace(
            lado("A"),
            ambiguos=(
                JugadorAmbiguoImportacionDTO(
                    0,
                    "PAZ, ANA",
                    "Ana",
                    "Paz",
                    (CandidatoAmbiguoDTO(JugadorDTO("Ana Paz", 4, 2012), False, True),),
                ),
            ),
        ),
        lado("B"),
        (),
        False,
    )
    mocks["importar"].preview.return_value = con_ambiguos
    mocks["selector"].pick_files = archivos(FIXTURE_EXCEL, roto, FIXTURE_PDF)
    vista = armar()
    elegir(vista)

    [(ambiguos, _), (rechazado, causa), (repetido, de_cual)] = estados(vista)
    assert (ambiguos, rechazado, repetido) == (ESTADO_AMBIGUOS, ESTADO_RECHAZADO, ESTADO_REPETIDO)
    assert causa and "Traceback" not in causa
    assert de_cual == f"Es el mismo partido que {FIXTURE_EXCEL.name}."
    assert not revisando(vista)  # con varios archivos no se abre ninguno solo
    assert len([c for c in controles(vista) if isinstance(c, ft.TextButton) and c.content == TEXTO_BOTON_REVISAR]) == 1
    mocks["importar"].preview.assert_called_once()  # el repetido y el roto no llegan al caso de uso


def test_una_planilla_que_no_coincide_con_totales_queda_rechazada(armar, mocks):
    mocks["importar"].preview.return_value = replace(PREVIEW, diferencias=(Diferencia("A", "puntos", 30, 35),))
    vista = armar()
    elegir(vista)

    assert estados(vista) == [(ESTADO_RECHAZADO, "La planilla no coincide con su fila TOTALES.")]
    assert errores(vista) == ["La planilla no coincide con su fila TOTALES."]
    assert not revisando(vista)


def test_una_planilla_rechazada_por_totales_se_puede_importar_con_los_totales_recalculados(
    armar, mocks, page, monkeypatch
):
    mal = replace(PLANILLA, local=replace(PLANILLA.local, totales=replace(PLANILLA.local.totales, faltasCometidas=99)))
    monkeypatch.setattr(pantalla, "leer_planilla", lambda ruta: mal)
    mocks["importar"].preview.side_effect = [replace(PREVIEW, diferencias=(Diferencia("A", "faltas", 1, 9),)), PREVIEW]
    vista = armar()
    elegir(vista)
    assert estados(vista)[0] == (ESTADO_RECHAZADO, "La planilla no coincide con su fila TOTALES.")

    boton(vista, TEXTO_BOTON_RECALCULAR).on_click()
    [dialogo] = page.show_dialog.call_args.args
    assert "faltasCometidas: jugadores" in dialogo.content.value
    next(b for b in dialogo.actions if b.content == TEXTO_CONFIRMAR_RECALCULAR).on_click()

    assert estados(vista)[0] == (ESTADO_LISTO, "TOTALES recalculados por la app con la suma de los jugadores.")
    assert mocks["importar"].preview.call_args.args[0] == PLANILLA  # la suma de los jugadores es la del fixture


def test_el_aviso_de_totales_recalculados_dice_si_cambia_el_resultado():
    sin_puntos = aviso_totales_recalculados(PLANILLA, [Diferencia("CLUB LOS AROMOS", "faltasCometidas", 12, 13)])
    mal = replace(PLANILLA, local=replace(PLANILLA.local, totales=replace(PLANILLA.local.totales, puntos=40)))
    con_puntos = aviso_totales_recalculados(mal, [Diferencia("CLUB LOS AROMOS", "puntos", 35, 40)])

    assert "faltasCometidas: jugadores 12, TOTALES 13" in sin_puntos and "resultado" not in sin_puntos
    assert "Atención: cambia el resultado del partido. 40-58 pasa a 35-58." in con_puntos


def test_ya_cargado_al_confirmar_marca_el_archivo_y_vuelve_a_la_tanda(armar, mocks):
    error = PartidoYaCargadoError("El partido A vs B del 2026-05-10 ya está cargado en esa competencia y categoría.")
    mocks["importar"].confirmar.side_effect = error
    vista = armar()
    elegir(vista)
    campo(vista, CAMPO_FECHA).value = "2026-05-10"

    boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).on_click()

    assert estados(vista) == [(ESTADO_YA_CARGADO, str(error))]
    assert not revisando(vista)


def test_descartar_lo_que_la_vista_previa_dio_como_ya_cargado_cuenta_como_ya_cargado(armar, mocks):
    mocks["importar"].preview.return_value = replace(PREVIEW, ya_cargado=True)
    vista = armar()
    elegir(vista)

    boton(vista, TEXTO_BOTON_DESCARTAR_PLANILLA).on_click()

    assert estados(vista) == [(ESTADO_YA_CARGADO, "Ya estaba en la base.")]


def test_al_terminar_la_tanda_muestra_el_resumen_y_lo_deja_en_el_log_sin_nombres(
    armar, mocks, registros_log, monkeypatch
):
    otra = replace(PLANILLA, competencia="OTRA")
    mocks["importar"].confirmar.return_value = IngestReportDTO(
        7, resultado_lista("AROMOS", 12), resultado_lista("RIBERA", 12), 0
    )
    mocks["selector"].pick_files = archivos(FIXTURE_EXCEL, FIXTURE_PDF, FIXTURE_EXCEL.with_name("otra.xlsx"))
    monkeypatch.setattr(
        pantalla, "leer_planilla", lambda ruta: otra if ruta.name == "otra.xlsx" else leer_planilla(ruta)
    )
    vista = armar()
    elegir(vista)
    assert [e for e, _ in estados(vista)] == [ESTADO_LISTO, ESTADO_REPETIDO, ESTADO_LISTO]

    revisar(vista, 0)
    campo(vista, CAMPO_FECHA).value = "2026-05-10"
    boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).on_click()
    assert not any(t.startswith("Tanda terminada") for t in textos(vista))  # falta el tercero
    revisar(vista, 0)  # el unico "Revisar" que queda es el del tercero
    boton(vista, TEXTO_BOTON_DESCARTAR_PLANILLA).on_click()

    assert [e for e, _ in estados(vista)] == [ESTADO_IMPORTADO, ESTADO_REPETIDO, ESTADO_DESCARTADO]
    assert "Tanda terminada: 1 importados, 0 ya cargados, 1 descartados y 1 rechazados." in textos(vista)
    [registro] = [r for r in registros_log if getattr(r, "evento", None) == "tanda_planillas_terminada"]
    assert (registro.archivos, registro.importados, registro.descartados, registro.rechazados) == (3, 1, 1, 1)
    assert registro.causas == ["repetido"]
    assert "AROMOS" not in registro.getMessage() and FIXTURE_EXCEL.name not in str(registro.__dict__)


def test_el_destino_y_la_fecha_elegidos_en_la_tanda_se_conservan_al_revisar_cada_archivo(armar, mocks, monkeypatch):
    otra_competencia = CompetenciaDTO(idCompetencia=11, nombre="Federativo", anio=2024, tipo="FEDERATIVO")
    mocks["listar_comp"].ejecutar.return_value = [ASOCIACION, otra_competencia]
    mocks["importar"].confirmar.return_value = IngestReportDTO(
        7, resultado_lista("AROMOS", 12), resultado_lista("RIBERA", 12), 0
    )
    otra = replace(PLANILLA, competencia="OTRA")
    mocks["selector"].pick_files = archivos(FIXTURE_EXCEL, FIXTURE_EXCEL.with_name("otra.xlsx"))
    monkeypatch.setattr(
        pantalla, "leer_planilla", lambda ruta: otra if ruta.name == "otra.xlsx" else leer_planilla(ruta)
    )
    vista = armar()
    elegir(vista)
    assert desplegable(vista, "Competencia").value == "10"  # la sugerencia de la primera planilla
    assert campo(vista, CAMPO_FECHA) in por_clave(vista, SELECTORES_TANDA).controls

    desplegable(vista, "Competencia").value = "11"  # se elige una vez, arriba de la tabla
    campo(vista, CAMPO_FECHA).value = "2024-01-01"
    revisar(vista, 0)
    boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).on_click()
    revisar(vista, 0)

    assert desplegable(vista, "Competencia").value == "11"
    assert campo(vista, CAMPO_FECHA).value == "2024-01-01"
    assert mocks["importar"].confirmar.call_args.args[1:4] == (11, 2, "2024-01-01")


def boton_lote(vista: ft.View) -> ft.FilledButton:
    return next(
        c
        for c in controles(vista)
        if isinstance(c, ft.FilledButton) and str(c.content).startswith(TEXTO_BOTON_IMPORTAR_SELECCIONADOS)
    )


@pytest.fixture
def tanda_de_tres(armar, mocks, monkeypatch):
    """Dos archivos listos y uno con nombres por resolver: solo los listos se pueden tildar."""
    con_ambiguos = replace(
        PREVIEW,
        local=replace(
            lado("A"),
            ambiguos=(
                JugadorAmbiguoImportacionDTO(
                    0, "PAZ, ANA", "Ana", "Paz", (CandidatoAmbiguoDTO(JugadorDTO("Ana Paz", 4, 2012), False, True),)
                ),
            ),
        ),
    )
    mocks["importar"].preview.side_effect = [PREVIEW, PREVIEW, con_ambiguos]
    planillas = {n: replace(PLANILLA, competencia=n) for n in ("uno.xlsx", "dos.xlsx", "tres.xlsx")}
    monkeypatch.setattr(pantalla, "leer_planilla", lambda ruta: planillas[ruta.name])
    mocks["selector"].pick_files = archivos(*(FIXTURES / n for n in planillas))
    vista = armar()
    elegir(vista)
    return vista


def test_seleccionar_todos_los_listos_deja_afuera_los_que_tienen_nombres_por_resolver(tanda_de_tres):
    vista = tanda_de_tres
    assert boton_lote(vista).disabled is True

    casilla(vista, TEXTO_SELECCIONAR_LISTOS).value = True
    casilla(vista, TEXTO_SELECCIONAR_LISTOS).on_change()

    assert boton_lote(vista).content == f"{TEXTO_BOTON_IMPORTAR_SELECCIONADOS} (2)"
    tildadas = [c for c in controles(por_clave(vista, TABLA_TANDA)) if isinstance(c, ft.Checkbox)]
    assert [c.value for c in tildadas] == [True, True]  # el de ambiguos no tiene casilla


def test_importar_seleccionados_sin_fecha_avisa_y_no_guarda(tanda_de_tres, mocks):
    vista = tanda_de_tres
    [primera, _] = [c for c in controles(por_clave(vista, TABLA_TANDA)) if isinstance(c, ft.Checkbox)]
    primera.value = True
    primera.on_change()

    boton_lote(vista).on_click()

    assert errores(vista)[0].startswith("Indicá la fecha (AAAA-MM-DD) para los partidos seleccionados")
    mocks["importar"].confirmar.assert_not_called()


def test_importar_seleccionados_guarda_cada_uno_y_uno_que_falla_no_frena_al_resto(tanda_de_tres, mocks):
    vista = tanda_de_tres
    mocks["importar"].confirmar.side_effect = [PartidoYaCargadoError("Ya está cargado."), None]
    campo(vista, CAMPO_FECHA).value = "2024-01-01"
    casilla(vista, TEXTO_SELECCIONAR_LISTOS).value = True
    casilla(vista, TEXTO_SELECCIONAR_LISTOS).on_change()

    boton_lote(vista).on_click()

    assert [c.args[1:] for c in mocks["importar"].confirmar.call_args_list] == [(10, 2, "2024-01-01")] * 2
    assert estados(vista) == [
        (ESTADO_YA_CARGADO, "Ya está cargado."),
        (ESTADO_IMPORTADO, ""),
        (ESTADO_AMBIGUOS, ""),
    ]
    assert "Se importaron 1 de 2 partidos seleccionados." in textos(vista)
    assert boton_lote(vista).disabled is True


def test_tanda_de_cuatro_archivos_contra_sqlite_importa_solo_el_valido(db_conexion_sin_seed, page, sesion, monkeypatch):
    """Testing minimo de la US-207: uno valido, uno ya cargado, uno que no coincide con TOTALES y el PDF del valido."""
    conn = db_conexion_sin_seed
    repo_club, repo_comp = SqliteClubRepositorio(conn), SqliteCompetenciaRepositorio(conn)
    repo_jug, repo_partido = SqliteJugadorRepositorio(conn), SqlitePartidoRepositorio(conn)
    uow = SqliteUnidadDeTrabajo(conn)
    cat = CrearCategoriaUseCase(repo_comp, unidad_de_trabajo=uow).ejecutar(CrearCategoriaDTO(nombre="U13MX"))
    comp = CrearCompetenciaUseCase(repo_comp, unidad_de_trabajo=uow).ejecutar(
        CrearCompetenciaDTO(nombre="Asociación", anio=2026, idCategorias=[])
    )
    assert cat is not None and comp is not None
    uc = ImportarPlanillaPartidoUseCase(
        ImportarListaBuenaFeUseCase(repo_club, repo_comp, repo_jug, uow),
        CargarPartidoUseCase(repo_partido, repo_comp, repo_jug, repo_club, uow),
        repo_partido,
        uow,
    )
    # Otro partido de la misma fecha (otros clubes), ya guardado antes de la tanda
    ya_cargada = replace(
        PLANILLA,
        local=replace(PLANILLA.local, club="CLUB EL OMBU"),
        visitante=replace(PLANILLA.visitante, club="ATLETICO SAN MARTIN"),
    )
    uc.confirmar(ya_cargada, comp.idCompetencia, cat.idCategoria, "2026-05-10")
    totales_mal = replace(
        PLANILLA,
        local=replace(PLANILLA.local, club="CLUB LAS TALAS", totales=replace(PLANILLA.local.totales, puntos=99)),
    )
    falsos = {"ya_cargada.xlsx": ya_cargada, "totales_mal.xlsx": totales_mal}
    monkeypatch.setattr(pantalla, "leer_planilla", lambda ruta: falsos.get(ruta.name) or leer_planilla(ruta))
    selector = MagicMock(spec=ft.FilePicker)
    selector.pick_files = archivos(
        FIXTURE_EXCEL, FIXTURES / "ya_cargada.xlsx", FIXTURES / "totales_mal.xlsx", FIXTURE_PDF
    )
    vista = crear_import_view(
        page,
        uc,
        ListarCompetenciasUseCase(repo_comp),
        ListarCategoriasUseCase(repo_comp),
        sesion,
        selector_archivo=selector,
    )

    elegir(vista)
    assert [e for e, _ in estados(vista)] == [ESTADO_LISTO, ESTADO_LISTO, ESTADO_RECHAZADO, ESTADO_REPETIDO]

    revisar(vista, 0)
    campo(vista, CAMPO_FECHA).value = "2026-05-10"
    boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).on_click()
    revisar(vista, 0)  # el ya cargado: la fecha se conserva entre archivos y la vista previa lo detecta
    assert boton(vista, TEXTO_BOTON_CONFIRMAR_PLANILLA).disabled is True
    boton(vista, TEXTO_BOTON_DESCARTAR_PLANILLA).on_click()

    assert [e for e, _ in estados(vista)] == [ESTADO_IMPORTADO, ESTADO_YA_CARGADO, ESTADO_RECHAZADO, ESTADO_REPETIDO]
    assert "Tanda terminada: 1 importados, 1 ya cargados, 0 descartados y 2 rechazados." in textos(vista)
    assert conn.execute("SELECT COUNT(*) FROM partido").fetchone()[0] == 2  # el de antes y el valido
