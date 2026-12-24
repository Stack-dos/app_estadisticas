"""Pantalla "Importar planilla" (US-217 y US-207): elegir los archivos, revisar cada partido y confirmarlo.

Usa `ImportarPlanillaPartidoUseCase` (US-216): `preview()` cada vez que cambia la fecha, la competencia, la
categoria o "invertir", y `confirmar()` al final. La vista previa la dibuja `components/vista_previa_planilla.py`.

US-207: se pueden elegir varios archivos (una tanda). Cada uno aparece con su estado; los que se pueden importar se
revisan y se confirman de a uno, porque la planilla no trae la fecha. Un archivo rechazado no frena a los demas, y
el Excel y el PDF del mismo partido se detectan con `misma_planilla` antes de guardar ninguno. La tanda vive en la
pantalla: no hay casos de uso nuevos. Con un solo archivo se abre directo su revision.

La fecha, la competencia y la categoria son de la tanda: se eligen una vez arriba de la tabla (la primera planilla
sugiere el destino) y se conservan al revisar cada archivo. Cambiarlas en una revision las cambia para los que
siguen.

Una planilla que no coincide con su fila `TOTALES` se puede importar igual, con un aviso: la app reemplaza en
`TOTALES` lo que no coincide por la suma de los jugadores (`con_totales_recalculados`).

Los archivos "Listo para revisar" (sin nombres por resolver) se pueden tildar e importar juntos, sin revisarlos, con
la fecha y el destino de la tanda. Cada uno va en su propia transaccion: si uno falla, queda con su causa y los
demas se importan igual.

No pide club activo: la planilla puede ser de dos clubes que no son del usuario.
"""

from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import flet as ft

from aplicacion.casos_uso.importar_planilla_partido import ImportarPlanillaPartidoUseCase
from aplicacion.casos_uso.listar_categorias import ListarCategoriasUseCase
from aplicacion.casos_uso.listar_competencias import ListarCompetenciasUseCase
from aplicacion.dtos.categoria_dto import CategoriaDTO
from aplicacion.dtos.competencia_dto import CompetenciaDTO
from aplicacion.dtos.ingest_dto import Diferencia, IngestReportDTO, PlanillaPartidoDTO
from aplicacion.dtos.partido_dto import CuartoDTO
from aplicacion.servicios.misma_planilla import misma_planilla
from aplicacion.servicios.session_manager import SessionManager
from aplicacion.servicios.validar_totales import con_totales_recalculados, validar_totales
from dominio.exceptions import DatoInvalidoError, PartidoYaCargadoError
from infraestructura.ingest.lectores import LECTORES_PLANILLA, leer_planilla
from infraestructura.logger import get_logger
from infraestructura.ui.flet.components.confirmacion import pedir_confirmacion
from infraestructura.ui.flet.components.pagina import contenido_desplazable, crear_pagina, crear_vista_interna
from infraestructura.ui.flet.components.puntos_por_cuarto import BloquePuntosPorCuarto, etiqueta_periodo
from infraestructura.ui.flet.components.tabla_datos import crear_tabla_datos
from infraestructura.ui.flet.components.vista_previa_planilla import (
    Resoluciones,
    crear_vista_previa_planilla,
    diferencias_destino_planilla,
    sugerir_destino,
)
from infraestructura.ui.flet.errores import crear_etiqueta_error, ejecutar_mostrando_errores, registrar_error
from infraestructura.ui.flet.estilo import ESPACIO
from utils import fecha_iso

logger = get_logger(__name__)

RUTA_IMPORTAR = "/partidos/importar"
TEXTO_BOTON_ELEGIR = "Elegir planillas"
TEXTO_BOTON_REVISAR = "Revisar"
TEXTO_BOTON_RECALCULAR = "Recalcular totales"
TEXTO_CONFIRMAR_RECALCULAR = "Importar con los totales recalculados"
CAUSA_TOTALES = "La planilla no coincide con su fila TOTALES."
CAUSA_RECALCULADA = "TOTALES recalculados por la app con la suma de los jugadores."
TEXTO_INVERTIR = "Invertir local y visitante"
PANEL_REVISION = "panel_revision_planilla"
SELECTORES_TANDA = "selectores_tanda_planillas"
TEXTO_SELECCIONAR_LISTOS = "Seleccionar todos los listos"
TEXTO_BOTON_IMPORTAR_SELECCIONADOS = "Importar seleccionados"
TABLA_TANDA = "tabla_tanda_planillas"
COLUMNAS_TANDA = ("Archivo", "Partido", "Estado", "Detalle", "Acción")
# Estados de cada archivo de la tanda (US-207 AC1)
ESTADO_LISTO = "Listo para revisar"
ESTADO_AMBIGUOS = "Con nombres por resolver"
ESTADO_REPETIDO = "Repetido en la tanda"
ESTADO_RECHAZADO = "Rechazado"
ESTADO_YA_CARGADO = "Ya cargado"
ESTADO_IMPORTADO = "Importado"
ESTADO_DESCARTADO = "Descartado"
ESTADOS_PENDIENTES = {ESTADO_LISTO, ESTADO_AMBIGUOS}
# `BloquePuntosPorCuarto` pide un id por equipo y los clubes pueden no existir todavia: van ids provisorios.
_ID_LOCAL, _ID_VISITANTE = 1, 2


@dataclass
class ArchivoTanda:
    """Un archivo elegido y en que quedo.

    `causa` es lo que ve el usuario; `motivo` es un codigo sin nombres para el log (F02): `formato`, `totales`,
    `repetido`, `ya_cargado` o `error`.
    """

    nombre: str
    planilla: PlanillaPartidoDTO | None
    estado: str
    causa: str = ""
    motivo: str = ""

    @property
    def partido(self) -> str:
        if self.planilla is None:
            return "—"
        return f"{self.planilla.local.club} vs {self.planilla.visitante.club}"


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


def aviso_totales_recalculados(planilla: PlanillaPartidoDTO, diferencias: list[Diferencia]) -> str:
    """Lo que va a cambiar si se recalculan los `TOTALES`; si cambian los puntos, lo dice aparte: es el resultado."""
    lineas = [
        "La fila TOTALES no coincide con la suma de los jugadores:",
        *(f"• {d.equipo}, {d.columna}: jugadores {d.suma:g}, TOTALES {d.total:g}" for d in diferencias),
        "",
        "Se va a importar con la suma de los jugadores en lugar de esos valores de TOTALES.",
    ]
    if any(d.columna == "puntos" for d in diferencias):
        nueva = con_totales_recalculados(planilla)
        lineas.append(
            f"Atención: cambia el resultado del partido. {planilla.local.totales.puntos}-"
            f"{planilla.visitante.totales.puntos} pasa a {nueva.local.totales.puntos}-{nueva.visitante.totales.puntos}."
        )
    return "\n".join(lineas)


def contar_tanda(tanda: list[ArchivoTanda]) -> dict[str, int]:
    """Cuantos archivos quedaron en cada grupo del resumen (US-207 AC3). Un repetido cuenta como rechazado."""
    cuenta = Counter(a.estado for a in tanda)
    return {
        "importados": cuenta[ESTADO_IMPORTADO],
        "ya_cargados": cuenta[ESTADO_YA_CARGADO],
        "descartados": cuenta[ESTADO_DESCARTADO],
        "rechazados": cuenta[ESTADO_RECHAZADO] + cuenta[ESTADO_REPETIDO],
    }


def resumen_tanda(tanda: list[ArchivoTanda]) -> str:
    """El resumen de una tanda terminada; el detalle de cada rechazado queda en la tabla."""
    n = contar_tanda(tanda)
    return (
        f"Tanda terminada: {n['importados']} importados, {n['ya_cargados']} ya cargados, "
        f"{n['descartados']} descartados y {n['rechazados']} rechazados."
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
    Arma la pantalla de importacion de planillas de partido. Exige sesion, no club activo.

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
    tanda: list[ArchivoTanda] = []
    actual: list[int] = []  # el indice del archivo en revision, si hay uno
    bloque_cuartos: list[BloquePuntosPorCuarto] = []
    ultimo_ya_cargado = [False]  # lo que dijo la ultima vista previa: si se descarta, cuenta como ya cargado
    seleccionados: set[int] = set()  # indices de la tanda tildados para importar juntos

    error_archivo = crear_etiqueta_error()
    error_revision = crear_etiqueta_error()
    resultado = ft.Text(value="", color=ft.Colors.PRIMARY, visible=False)
    resumen = ft.Text(value="", weight=ft.FontWeight.W_600, visible=False)
    contenedor_tanda = ft.Column()
    panel_revision = ft.Container(key=PANEL_REVISION, visible=False)

    campo_fecha = ft.TextField(
        label="Fecha (AAAA-MM-DD)", hint_text="La planilla no la trae: si no la sabés, una de esa temporada"
    )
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

    def _planilla(indice: int) -> PlanillaPartidoDTO:
        planilla = tanda[indice].planilla
        if planilla is None:  # solo se ofrece revisar los archivos que se pudieron leer
            raise RuntimeError(f"El archivo {indice} de la tanda no tiene planilla para revisar")
        return planilla

    def _sugerir_destino_si_falta(planilla: PlanillaPartidoDTO) -> None:
        """La primera planilla de la tanda propone el destino; despues se respeta lo que se eligio."""
        if any(str(c.idCompetencia) == dd_competencia.value for c in competencias) and any(
            str(c.idCategoria) == dd_categoria.value for c in categorias
        ):
            return
        competencia, categoria = sugerir_destino(planilla, competencias, categorias)
        dd_competencia.value = str(competencia.idCompetencia)
        dd_categoria.value = str(categoria.idCategoria)

    def _boton_revisar(indice: int) -> ft.TextButton:
        # Funcion aparte para que cada boton capture su propio `indice` y no el ultimo del bucle.
        return ft.TextButton(TEXTO_BOTON_REVISAR, on_click=lambda: revisar(indice))

    def _boton_recalcular(indice: int) -> ft.TextButton:
        return ft.TextButton(TEXTO_BOTON_RECALCULAR, on_click=lambda: recalcular_totales(indice))

    def _casilla(indice: int) -> ft.Checkbox:
        casilla = ft.Checkbox(value=indice in seleccionados, tooltip="Importar sin revisar")

        def alternar() -> None:
            if casilla.value:
                seleccionados.add(indice)
            else:
                seleccionados.discard(indice)
            _dibujar_lote()
            page.update()

        casilla.on_change = alternar
        return casilla

    def _accion(indice: int, archivo: ArchivoTanda) -> ft.Control | str:
        if archivo.estado == ESTADO_LISTO:
            return ft.Row([_casilla(indice), _boton_revisar(indice)], spacing=0, tight=True)
        if archivo.estado in ESTADOS_PENDIENTES:
            return _boton_revisar(indice)
        if archivo.motivo == "totales":
            return _boton_recalcular(indice)
        return ""

    def _listos() -> set[int]:
        return {i for i, a in enumerate(tanda) if a.estado == ESTADO_LISTO}

    def _dibujar_lote() -> None:
        seleccionados.intersection_update(_listos())
        listos = _listos()
        fila_lote.visible = bool(listos) and not actual
        casilla_todos.value = bool(listos) and seleccionados == listos
        boton_lote.disabled = not seleccionados
        boton_lote.content = f"{TEXTO_BOTON_IMPORTAR_SELECCIONADOS} ({len(seleccionados)})"

    def seleccionar_listos() -> None:
        seleccionados.clear()
        if casilla_todos.value:
            seleccionados.update(_listos())
        _dibujar_tanda()
        page.update()

    def _dibujar_tanda() -> None:
        _dibujar_lote()
        filas = [(a.nombre, a.partido, a.estado, a.causa, _accion(i, a)) for i, a in enumerate(tanda)]
        contenedor_tanda.controls = [crear_tabla_datos(COLUMNAS_TANDA, filas, clave=TABLA_TANDA)] if tanda else []
        # Los mismos controles que usa la revision: un control de Flet tiene un solo padre, se mueven de lugar
        selectores_tanda.controls = [campo_fecha, dd_competencia, dd_categoria] if tanda else []
        selectores_tanda.visible = bool(tanda)

    def _terminar_si_corresponde() -> None:
        """Cuando no queda nada por revisar, muestra el resumen y deja el mismo detalle en el log (AC3)."""
        if not tanda or any(a.estado in ESTADOS_PENDIENTES for a in tanda):
            return
        # Sin nombres de archivos, clubes ni jugadores en el log (F02): cantidades y codigos de causa.
        logger.info(
            "Tanda de planillas terminada",
            extra={
                "evento": "tanda_planillas_terminada",
                "archivos": len(tanda),
                **contar_tanda(tanda),
                "causas": [a.motivo for a in tanda if a.motivo],
            },
        )
        if len(tanda) > 1:
            resumen.value = resumen_tanda(tanda)
            resumen.visible = True

    def _cerrar_revision() -> None:
        actual.clear()
        error_revision.value = ""
        panel_revision.content = None
        panel_revision.visible = False
        pagina_inicio.visible = True
        _dibujar_tanda()

    def _marcar(estado: str, causa: str = "", motivo: str = "") -> None:
        """Deja el archivo en revision con su estado final y vuelve a la tanda."""
        archivo = tanda[actual[0]]
        archivo.estado, archivo.causa, archivo.motivo = estado, causa, motivo
        _cerrar_revision()
        _terminar_si_corresponde()

    def _dibujar_revision() -> None:
        """Pide la vista previa con lo elegido y la dibuja en lugar de la tanda (US-217 AC2)."""
        archivo = tanda[actual[0]]
        planilla = _planilla(actual[0])
        invertir = bool(casilla_invertir.value)
        selectores_tanda.controls = []
        fila_lote.visible = False
        # Mientras la fecha no sea valida se revisa sin ella: no se puede saber si el partido ya esta cargado
        vista_previa = importar_planilla_uc.preview(
            planilla,
            int(dd_competencia.value or 0),
            int(dd_categoria.value or 0),
            fecha=fecha_iso(campo_fecha.value or ""),
            invertir=invertir,
        )
        ultimo_ya_cargado[0] = vista_previa.ya_cargado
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
            subtitulo=f"Vista previa de {archivo.nombre}: todavía no se guardó nada",
        )
        panel_revision.visible = True
        pagina_inicio.visible = False

    def recalcular() -> None:
        if not actual:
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

    def _clasificar(ruta: Path) -> ArchivoTanda:
        """Lee un archivo y decide su estado inicial. Un error queda en ese archivo y no frena a los demas (AC1)."""
        try:
            planilla = leer_planilla(ruta)
        except Exception as e:
            return ArchivoTanda(ruta.name, None, ESTADO_RECHAZADO, registrar_error(e), "formato")
        # Contra los anteriores de la tanda: en la base todavia no hay ninguno para que lo vea `ya_cargado` (AC2)
        previo = next(
            (a for a in tanda if a.estado != ESTADO_RECHAZADO and a.planilla and misma_planilla(a.planilla, planilla)),
            None,
        )
        if previo is not None:
            return ArchivoTanda(
                ruta.name, planilla, ESTADO_REPETIDO, f"Es el mismo partido que {previo.nombre}.", "repetido"
            )
        return _clasificar_planilla(ruta.name, planilla)

    def _clasificar_planilla(nombre: str, planilla: PlanillaPartidoDTO) -> ArchivoTanda:
        """El estado de una planilla ya leida segun su vista previa: rechazada, con ambiguos o lista."""
        try:
            _sugerir_destino_si_falta(planilla)
            vista_previa = importar_planilla_uc.preview(
                planilla, int(dd_competencia.value or 0), int(dd_categoria.value or 0)
            )
        except Exception as e:
            return ArchivoTanda(nombre, planilla, ESTADO_RECHAZADO, registrar_error(e), "error")
        if vista_previa.diferencias:
            return ArchivoTanda(nombre, planilla, ESTADO_RECHAZADO, CAUSA_TOTALES, "totales")
        con_ambiguos = vista_previa.local.tiene_ambiguos or vista_previa.visitante.tiene_ambiguos
        return ArchivoTanda(nombre, planilla, ESTADO_AMBIGUOS if con_ambiguos else ESTADO_LISTO)

    def recalcular_totales(indice: int) -> None:
        """Pide confirmacion con lo que cambia y, si se acepta, deja el archivo para revisar con los TOTALES nuevos."""
        archivo, planilla = tanda[indice], _planilla(indice)

        def aceptar() -> None:
            nuevo = _clasificar_planilla(archivo.nombre, con_totales_recalculados(planilla))
            if nuevo.estado in ESTADOS_PENDIENTES:
                nuevo.causa, nuevo.motivo = CAUSA_RECALCULADA, "totales_recalculados"
            tanda[indice] = nuevo
            error_archivo.value = ""
            _dibujar_tanda()
            page.update()

        pedir_confirmacion(
            page,
            TEXTO_CONFIRMAR_RECALCULAR,
            aviso_totales_recalculados(planilla, validar_totales(planilla)),
            aceptar,
            texto_confirmar=TEXTO_CONFIRMAR_RECALCULAR,
            peligroso=True,  # cambia lo que dice el archivo, y a veces el resultado (F15)
        )

    def cargar_tanda(rutas: list[Path]) -> None:
        """Lee los archivos elegidos y muestra cada uno con su estado; con uno solo abre su revision."""
        resultado.visible = resumen.visible = False
        tanda.clear()
        _cerrar_revision()

        def accion() -> None:
            competencias[:] = listar_competencias_uc.ejecutar()
            categorias[:] = listar_categorias_uc.ejecutar()
            if not competencias or not categorias:
                raise DatoInvalidoError("Creá al menos una competencia y una categoría antes de importar una planilla.")
            dd_competencia.options = [
                ft.dropdown.Option(key=str(c.idCompetencia), text=f"{c.nombre} ({c.anio})") for c in competencias
            ]
            dd_categoria.options = [ft.dropdown.Option(key=str(c.idCategoria), text=c.nombre) for c in categorias]
            for ruta in rutas:
                tanda.append(_clasificar(ruta))

        error_archivo.value = ""
        ejecutar_mostrando_errores(accion, error_archivo, nombre="importar_planilla.leer_archivos")
        _dibujar_tanda()
        if len(tanda) == 1 and tanda[0].estado in ESTADOS_PENDIENTES:
            revisar(0)
            return
        if len(tanda) == 1 and tanda[0].causa:
            error_archivo.value = tanda[0].causa  # un solo archivo rechazado: el motivo a la vista (US-217 AC3)
        _terminar_si_corresponde()
        page.update()

    def revisar(indice: int) -> None:
        """Abre la vista previa de un archivo de la tanda con la fecha y el destino de la tanda."""

        def accion() -> None:
            casilla_invertir.value = False
            bloque_cuartos[:] = [BloquePuntosPorCuarto(al_cambiar=page.update)]
            actual[:] = [indice]
            _dibujar_revision()

        ejecutar_mostrando_errores(accion, error_archivo, nombre="importar_planilla.revisar")
        if error_archivo.value:
            _cerrar_revision()
        page.update()
        # La columna conserva el scroll de la tabla (larga con muchos archivos): la revision arranca arriba
        page.run_task(contenido_desplazable(vista).scroll_to, offset=0)

    async def elegir_archivos() -> None:
        """Abre el selector nativo, con varios archivos y las extensiones de `LECTORES_PLANILLA`."""
        archivos = await file_picker.pick_files(
            dialog_title="Importar planillas de partido",
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=extensiones_planilla(),
            allow_multiple=True,
        )
        rutas = [Path(a.path) for a in archivos or [] if a.path]
        if rutas:
            cargar_tanda(rutas)

    def confirmar(resoluciones_local: Resoluciones, resoluciones_visitante: Resoluciones) -> None:
        """Guarda este partido y vuelve a la tanda; si se rechaza, la causa queda a la vista (US-217 AC3)."""

        def accion() -> None:
            fecha = (campo_fecha.value or "").strip()
            if not fecha:
                raise DatoInvalidoError("Indicá la fecha del partido: la planilla no la trae.")
            try:
                reporte = importar_planilla_uc.confirmar(
                    _planilla(actual[0]),
                    int(dd_competencia.value or 0),
                    int(dd_categoria.value or 0),
                    fecha,
                    invertir=bool(casilla_invertir.value),
                    resoluciones_local=resoluciones_local,
                    resoluciones_visitante=resoluciones_visitante,
                    cuartos=pares_cuartos(bloque_cuartos[0].leer_cuartos(_ID_LOCAL, _ID_VISITANTE)),
                )
            except PartidoYaCargadoError as e:
                # No tiene arreglo desde la revision: el archivo queda como ya cargado y se sigue con los demas
                _marcar(ESTADO_YA_CARGADO, registrar_error(e), "ya_cargado")
                return
            resultado.value = resumen_importacion(reporte, fecha)
            resultado.visible = True
            _marcar(ESTADO_IMPORTADO)

        ejecutar_mostrando_errores(accion, error_revision, nombre="importar_planilla.confirmar")
        page.update()

    def importar_seleccionados() -> None:
        """Importa los tildados con la fecha y el destino de la tanda, cada uno por separado."""
        importados = [0]

        def accion() -> None:
            fecha = fecha_iso(campo_fecha.value or "")
            if fecha is None:
                raise DatoInvalidoError(
                    "Indicá la fecha (AAAA-MM-DD) para los partidos seleccionados: las planillas no la traen. "
                    "Si no la sabés, poné una de esa temporada."
                )
            for indice in sorted(seleccionados):
                archivo = tanda[indice]
                try:
                    importar_planilla_uc.confirmar(
                        _planilla(indice), int(dd_competencia.value or 0), int(dd_categoria.value or 0), fecha
                    )
                except PartidoYaCargadoError as e:
                    archivo.estado, archivo.causa, archivo.motivo = ESTADO_YA_CARGADO, registrar_error(e), "ya_cargado"
                except Exception as e:  # uno que falla no frena a los demas (AC1)
                    archivo.estado, archivo.causa, archivo.motivo = ESTADO_RECHAZADO, registrar_error(e), "error"
                else:
                    archivo.estado, archivo.causa = ESTADO_IMPORTADO, ""
                    importados[0] += 1
            resultado.value = f"Se importaron {importados[0]} de {len(seleccionados)} partidos seleccionados."
            resultado.visible = True
            seleccionados.clear()

        error_archivo.value = ""
        ejecutar_mostrando_errores(accion, error_archivo, nombre="importar_planilla.importar_seleccionados")
        _dibujar_tanda()
        _terminar_si_corresponde()
        page.update()

    def descartar() -> None:
        """Cierra la vista previa sin guardar nada (US-217 AC2)."""
        if ultimo_ya_cargado[0]:
            _marcar(ESTADO_YA_CARGADO, "Ya estaba en la base.", "ya_cargado")
        else:
            _marcar(ESTADO_DESCARTADO)
        page.update()

    selectores_tanda = ft.Row(key=SELECTORES_TANDA, spacing=ESPACIO, visible=False)
    casilla_todos = ft.Checkbox(label=TEXTO_SELECCIONAR_LISTOS, value=False, on_change=seleccionar_listos)
    boton_lote = ft.FilledButton(
        TEXTO_BOTON_IMPORTAR_SELECCIONADOS,
        icon=ft.Icons.PLAYLIST_ADD_CHECK,
        disabled=True,
        on_click=importar_seleccionados,
    )
    fila_lote = ft.Row([casilla_todos, boton_lote], spacing=ESPACIO, visible=False)
    pagina_inicio = crear_pagina(
        "Importar planilla",
        [
            ft.Text(
                "Elegí una o varias planillas de partido exportadas de Gesdeportiva. Cada partido se revisa y se "
                "guarda por separado: vas a completar la fecha y resolver los nombres que se parezcan a jugadores "
                "que ya tenés.",
                color=ft.Colors.ON_SURFACE_VARIANT,
            ),
            ft.Row(
                [ft.FilledButton(TEXTO_BOTON_ELEGIR, icon=ft.Icons.UPLOAD_FILE, on_click=elegir_archivos)],
                spacing=ESPACIO,
            ),
            error_archivo,
            resultado,
            resumen,
            selectores_tanda,
            fila_lote,
            contenedor_tanda,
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
