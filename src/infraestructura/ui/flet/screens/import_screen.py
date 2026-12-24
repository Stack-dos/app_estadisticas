"""Pantalla "Importar planilla" (US-217): elegir el archivo, completar y revisar, y confirmar, en un solo lugar.

Usa `ImportarPlanillaPartidoUseCase` (US-216): `preview()` cada vez que cambia la fecha, la competencia, la
categoria o "invertir", y `confirmar()` al final. La vista previa la dibuja `components/vista_previa_planilla.py`.

No pide club activo: la planilla puede ser de dos clubes que no son del usuario.
"""

from datetime import datetime
from pathlib import Path

import flet as ft

from aplicacion.casos_uso.importar_planilla_partido import ImportarPlanillaPartidoUseCase
from aplicacion.casos_uso.listar_categorias import ListarCategoriasUseCase
from aplicacion.casos_uso.listar_competencias import ListarCompetenciasUseCase
from aplicacion.dtos.categoria_dto import CategoriaDTO
from aplicacion.dtos.competencia_dto import CompetenciaDTO
from aplicacion.dtos.ingest_dto import IngestReportDTO, PlanillaPartidoDTO
from aplicacion.dtos.partido_dto import CuartoDTO
from aplicacion.servicios.session_manager import SessionManager
from dominio.exceptions import DatoInvalidoError
from infraestructura.ingest.lectores import LECTORES_PLANILLA, leer_planilla
from infraestructura.ui.flet.components.pagina import crear_pagina, crear_vista_interna
from infraestructura.ui.flet.components.puntos_por_cuarto import BloquePuntosPorCuarto, etiqueta_periodo
from infraestructura.ui.flet.components.vista_previa_planilla import (
    Resoluciones,
    crear_vista_previa_planilla,
    diferencias_destino_planilla,
    sugerir_destino,
)
from infraestructura.ui.flet.errores import crear_etiqueta_error, ejecutar_mostrando_errores
from infraestructura.ui.flet.estilo import ESPACIO
from utils import fecha_iso

RUTA_IMPORTAR = "/partidos/importar"
TEXTO_BOTON_ELEGIR = "Elegir planilla"
TEXTO_INVERTIR = "Invertir local y visitante"
PANEL_REVISION = "panel_revision_planilla"
# `BloquePuntosPorCuarto` pide un id por equipo y los clubes pueden no existir todavia: van ids provisorios.
_ID_LOCAL, _ID_VISITANTE = 1, 2


def extensiones_planilla() -> list[str]:
    """Extensiones sin punto para el `FilePicker`, derivadas de `LECTORES_PLANILLA` (AC1)."""
    return [ext.lstrip(".") for ext in LECTORES_PLANILLA]


def pares_cuartos(cuartos: list[CuartoDTO]) -> list[tuple[int, int]]:
    """
    Pasa lo que leyo `BloquePuntosPorCuarto` a los puntos `(local, visitante)` de cada periodo que pide `confirmar()`.

    Raises:
        DatoInvalidoError: Si un periodo tiene los puntos de un solo equipo, o si falta un periodo intermedio.
    """
    puntos = {(c.idClub, c.nroCuarto): c.puntos for c in cuartos}
    pares = []
    for nro in range(1, max((c.nroCuarto for c in cuartos), default=0) + 1):
        local, visitante = puntos.get((_ID_LOCAL, nro)), puntos.get((_ID_VISITANTE, nro))
        if local is None or visitante is None:
            raise DatoInvalidoError(f"Completá los puntos de los dos equipos en {etiqueta_periodo(nro)}.")
        pares.append((local, visitante))
    return pares


def resumen_importacion(reporte: IngestReportDTO, fecha: str) -> str:
    """Una linea con lo que guardo la importacion (AC de la US-216: el reporte de la ingesta)."""
    return (
        f"Partido importado: {reporte.local.nombre_club} vs {reporte.visitante.nombre_club}, {fecha}. "
        f"{reporte.jugadores_procesados} jugadores: {reporte.jugadores_creados} nuevos y "
        f"{reporte.jugadores_existentes} que ya estaban."
    )


def crear_import_view(
    page: ft.Page,
    importar_planilla_uc: ImportarPlanillaPartidoUseCase,
    listar_competencias_uc: ListarCompetenciasUseCase,
    listar_categorias_uc: ListarCategoriasUseCase,
    sesion: SessionManager,
    *,
    selector_archivo: ft.FilePicker | None = None,
) -> ft.View:
    """
    Arma la pantalla de importacion de una planilla de partido. Exige sesion, no club activo.

    Args:
        page (ft.Page): La ventana, para redibujar y abrir el calendario.
        importar_planilla_uc (ImportarPlanillaPartidoUseCase): Vista previa y confirmacion (US-216).
        listar_competencias_uc (ListarCompetenciasUseCase): Competencias para elegir el destino.
        listar_categorias_uc (ListarCategoriasUseCase): Categorias para elegir el destino.
        sesion (SessionManager): Sesion activa, para la barra superior.
        selector_archivo (ft.FilePicker | None): `FilePicker` inyectable en tests; en ejecucion se crea uno.

    Returns:
        ft.View: La pantalla para la ruta "/partidos/importar".
    """
    # Sin `key`, como en Listas de buena fe: con una fija, desde la segunda visita la pantalla no se dibuja.
    file_picker = selector_archivo if selector_archivo is not None else ft.FilePicker()
    competencias: list[CompetenciaDTO] = []
    categorias: list[CategoriaDTO] = []
    planilla_pendiente: list[PlanillaPartidoDTO] = []
    nombre_archivo: list[str] = []
    bloque_cuartos: list[BloquePuntosPorCuarto] = []

    error_archivo = crear_etiqueta_error()
    error_revision = crear_etiqueta_error()
    resultado = ft.Text(value="", color=ft.Colors.PRIMARY, visible=False)
    panel_revision = ft.Container(key=PANEL_REVISION, visible=False)

    campo_fecha = ft.TextField(label="Fecha (AAAA-MM-DD)", hint_text="La planilla no la trae")
    selector_fecha = ft.DatePicker(first_date=datetime(2000, 1, 1), last_date=datetime(2100, 12, 31))
    campo_fecha.suffix_icon = ft.IconButton(
        icon=ft.Icons.CALENDAR_MONTH, tooltip="Elegir fecha", on_click=lambda: page.show_dialog(selector_fecha)
    )
    dd_competencia = ft.Dropdown(label="Competencia", options=[], expand=True)
    dd_categoria = ft.Dropdown(label="Categoría", options=[], expand=True)
    casilla_invertir = ft.Checkbox(label=TEXTO_INVERTIR, value=False)

    def _competencia() -> CompetenciaDTO:
        return next(c for c in competencias if str(c.idCompetencia) == dd_competencia.value)

    def _categoria() -> CategoriaDTO:
        return next(c for c in categorias if str(c.idCategoria) == dd_categoria.value)

    def _cerrar_revision() -> None:
        planilla_pendiente.clear()
        error_revision.value = ""
        panel_revision.content = None
        panel_revision.visible = False
        pagina_inicio.visible = True

    def _dibujar_revision() -> None:
        """Pide la vista previa con lo elegido y la dibuja en lugar del inicio (AC2)."""
        planilla = planilla_pendiente[0]
        invertir = bool(casilla_invertir.value)
        # Mientras la fecha no sea valida se revisa sin ella: no se puede saber si el partido ya esta cargado
        vista_previa = importar_planilla_uc.preview(
            planilla,
            int(dd_competencia.value or 0),
            int(dd_categoria.value or 0),
            fecha=fecha_iso(campo_fecha.value or ""),
            invertir=invertir,
        )
        local, visitante = (planilla.visitante, planilla.local) if invertir else (planilla.local, planilla.visitante)
        bloque_cuartos[0].actualizar_equipos(local.club, visitante.club)
        panel_revision.content = crear_pagina(
            "Importar planilla",
            [
                crear_vista_previa_planilla(
                    planilla,
                    vista_previa,
                    invertir=invertir,
                    selectores=[campo_fecha, ft.Row([dd_competencia]), ft.Row([dd_categoria]), casilla_invertir],
                    diferencias_destino=diferencias_destino_planilla(planilla, _competencia(), _categoria()),
                    cuartos=bloque_cuartos[0].control,
                    error=error_revision,
                    al_confirmar=confirmar,
                    al_descartar=descartar,
                    actualizar=page.update,
                )
            ],
            subtitulo=f"Vista previa de {nombre_archivo[0]}: todavía no se guardó nada",
        )
        panel_revision.visible = True
        pagina_inicio.visible = False

    def recalcular() -> None:
        if not planilla_pendiente:
            return
        ejecutar_mostrando_errores(_dibujar_revision, error_revision, nombre="importar_planilla.preview")
        page.update()

    def al_elegir_fecha() -> None:
        if selector_fecha.value is not None:
            campo_fecha.value = selector_fecha.value.strftime("%Y-%m-%d")
        recalcular()

    selector_fecha.on_change = al_elegir_fecha
    # Al salir del campo y no con cada tecla: a medio escribir la fecha no es valida y redibujar le quita el foco
    campo_fecha.on_blur = recalcular
    campo_fecha.on_submit = recalcular
    dd_competencia.on_select = recalcular
    dd_categoria.on_select = recalcular
    casilla_invertir.on_change = recalcular

    def cargar_archivo(ruta: Path) -> None:
        """Lee el archivo elegido y abre la vista previa, o muestra el error de formato (AC3)."""
        resultado.value = ""
        resultado.visible = False

        def accion() -> None:
            planilla = leer_planilla(ruta)
            competencias[:] = listar_competencias_uc.ejecutar()
            categorias[:] = listar_categorias_uc.ejecutar()
            if not competencias or not categorias:
                raise DatoInvalidoError("Creá al menos una competencia y una categoría antes de importar una planilla.")
            competencia, categoria = sugerir_destino(planilla, competencias, categorias)
            dd_competencia.options = [
                ft.dropdown.Option(key=str(c.idCompetencia), text=f"{c.nombre} ({c.anio})") for c in competencias
            ]
            dd_categoria.options = [ft.dropdown.Option(key=str(c.idCategoria), text=c.nombre) for c in categorias]
            dd_competencia.value = str(competencia.idCompetencia)
            dd_categoria.value = str(categoria.idCategoria)
            casilla_invertir.value = False
            bloque_cuartos[:] = [BloquePuntosPorCuarto(al_cambiar=page.update)]
            planilla_pendiente[:] = [planilla]
            nombre_archivo[:] = [ruta.name]
            _dibujar_revision()

        error_archivo.value = ""
        ejecutar_mostrando_errores(accion, error_archivo, nombre="importar_planilla.leer_archivo")
        if error_archivo.value:
            _cerrar_revision()
        page.update()

    async def elegir_archivo() -> None:
        """Abre el selector nativo filtrado por las extensiones de `LECTORES_PLANILLA` (AC1)."""
        archivos = await file_picker.pick_files(
            dialog_title="Importar planilla de partido",
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=extensiones_planilla(),
            allow_multiple=False,
        )
        if not archivos or not archivos[0].path:
            return
        cargar_archivo(Path(archivos[0].path))

    def confirmar(resoluciones_local: Resoluciones, resoluciones_visitante: Resoluciones) -> None:
        """Guarda la planilla con lo elegido y muestra el resumen; si se rechaza, la causa queda a la vista (AC3)."""

        def accion() -> None:
            fecha = (campo_fecha.value or "").strip()
            if not fecha:
                raise DatoInvalidoError("Indicá la fecha del partido: la planilla no la trae.")
            reporte = importar_planilla_uc.confirmar(
                planilla_pendiente[0],
                int(dd_competencia.value or 0),
                int(dd_categoria.value or 0),
                fecha,
                invertir=bool(casilla_invertir.value),
                resoluciones_local=resoluciones_local,
                resoluciones_visitante=resoluciones_visitante,
                cuartos=pares_cuartos(bloque_cuartos[0].leer_cuartos(_ID_LOCAL, _ID_VISITANTE)),
            )
            _cerrar_revision()
            resultado.value = resumen_importacion(reporte, fecha)
            resultado.visible = True

        ejecutar_mostrando_errores(accion, error_revision, nombre="importar_planilla.confirmar")
        page.update()

    def descartar() -> None:
        """Cierra la vista previa sin guardar nada (AC2)."""
        _cerrar_revision()
        page.update()

    pagina_inicio = crear_pagina(
        "Importar planilla",
        [
            ft.Text(
                "Elegí la planilla de un partido exportada de Gesdeportiva. Antes de guardar vas a poder revisarla, "
                "completar la fecha y resolver los nombres que se parezcan a jugadores que ya tenés.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Row(
                [ft.FilledButton(TEXTO_BOTON_ELEGIR, icon=ft.Icons.UPLOAD_FILE, on_click=elegir_archivo)],
                spacing=ESPACIO,
            ),
            error_archivo,
            resultado,
        ],
        subtitulo=f"Excel o PDF ({', '.join(extensiones_planilla())})",
    )
    contenido = ft.Column(
        [pagina_inicio, panel_revision], spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH
    )
    vista = crear_vista_interna(page, sesion, RUTA_IMPORTAR, contenido)
    # Como en Listas de buena fe: en `vista.services` y no en `page.services` (Flet 1.1.3)
    vista.services.append(file_picker)
    return vista
