"""Pantalla de listas de buena fe del club activo (US-107): habilitar, quitar, vaciar o dar de baja.

US-113: el alta es masiva. El panel de la derecha muestra el plantel que todavia no esta en la lista, con
una casilla por jugador y "Seleccionar todos"; "Agregar seleccionados" agrega los validos y avisa cuales
no entraron y por que (no es todo o nada).

US-213: boton "Importar desde archivo" con `FilePicker` (acepta las extensiones de `LECTORES_LISTADO`),
vista previa sin efectos, resolucion de ambiguos y confirmacion o descarte. Mientras se importa, la vista previa
(`components/vista_previa_lista.py`) ocupa toda la pantalla en lugar de las listas.
"""

from pathlib import Path

import flet as ft

from aplicacion.casos_uso.agregar_jugadores_lista import AgregarJugadoresAListaBuenaFeUseCase
from aplicacion.casos_uso.eliminar_inscripcion import EliminarInscripcionUseCase
from aplicacion.casos_uso.importar_lista_buena_fe import ImportarListaBuenaFeUseCase
from aplicacion.casos_uso.listar_categorias import ListarCategoriasUseCase
from aplicacion.casos_uso.listar_competencias import ListarCompetenciasUseCase
from aplicacion.casos_uso.listar_inscripciones_club import ListarInscripcionesClubUseCase
from aplicacion.casos_uso.listar_jugador_club import ListarJugadoresClubUseCase
from aplicacion.casos_uso.listar_lista_buena_fe import ListarListaBuenaFeUseCase
from aplicacion.casos_uso.quitar_jugador_lista import QuitarJugadorDeListaBuenaFeUseCase
from aplicacion.casos_uso.vaciar_lista_buena_fe import VaciarListaBuenaFeUseCase
from aplicacion.dtos.categoria_dto import CategoriaDTO
from aplicacion.dtos.competencia_dto import CompetenciaDTO, InscripcionDTO
from aplicacion.dtos.ingest_dto import (
    ListadoJugadoresDTO,
    PreviewImportacionListaDTO,
    ResultadoImportacionListaDTO,
)
from aplicacion.dtos.jugador_dto import JugadorDTO
from aplicacion.dtos.lista_buena_fe_dto import AgregarJugadoresListaDTO, QuitarJugadorListaDTO
from aplicacion.servicios.session_manager import SessionManager
from dominio.exceptions import DatoInvalidoError
from infraestructura.ingest.lectores import LECTORES_LISTADO, leer_listado
from infraestructura.ui.flet.components.confirmacion import pedir_confirmacion
from infraestructura.ui.flet.components.pagina import crear_pagina, crear_vista_interna
from infraestructura.ui.flet.components.subnav_torneos import crear_subnav_torneos
from infraestructura.ui.flet.components.tabla_datos import crear_tabla_datos
from infraestructura.ui.flet.components.vista_previa_lista import (
    crear_vista_previa_lista,
    diferencias_destino,
    etiqueta_jugador,
)
from infraestructura.ui.flet.errores import crear_etiqueta_error, ejecutar_mostrando_errores
from infraestructura.ui.flet.estilo import ANCHO_FORMULARIO, ESPACIO, ESPACIO_CHICO, ESTILO_PELIGRO

TABLA_LISTA_BUENA_FE = "tabla_lista_buena_fe"
CASILLAS_PLANTEL = "casillas_plantel_disponible"
PANEL_IMPORTACION = "panel_importacion_lista"
TEXTO_BOTON_IMPORTAR = "Importar desde archivo"
OPCION_CLUB_ARCHIVO = "__archivo__"
COLUMNAS_LISTA = ("Jugador", "Año nac.", "Acción")
SIN_INSCRIPCIONES = "Tu club todavía no está inscripto en ningún torneo, y cada inscripción tiene su lista."
LISTA_VACIA = (
    "Esta lista todavía no tiene jugadores. Marcalos en el panel de la derecha o importá el archivo de la liga."
)
PLANTEL_COMPLETO = "Todo el plantel del club ya está en esta lista."
PLANTEL_VACIO = "El club no tiene jugadores. Cargalos en Jugadores."


def extensiones_listado() -> list[str]:
    """Extensiones sin punto para el `FilePicker`, derivadas de `LECTORES_LISTADO` (US-213 AC1)."""
    return [ext.lstrip(".") for ext in LECTORES_LISTADO]


def etiqueta_inscripcion(
    inscripcion: InscripcionDTO,
    competencias_por_id: dict[int, CompetenciaDTO],
    categorias_por_id: dict[int, CategoriaDTO],
) -> str:
    """Arma el texto legible de una inscripcion para mostrar en el desplegable."""
    comp = competencias_por_id.get(inscripcion.idCompetencia)
    cat = categorias_por_id.get(inscripcion.idCategoria)
    nombre_comp = f"{comp.nombre} ({comp.anio})" if comp is not None else f"Competencia #{inscripcion.idCompetencia}"
    nombre_cat = cat.nombre if cat is not None else f"Categoría #{inscripcion.idCategoria}"
    return f"{nombre_comp} — {nombre_cat}"


def _resumen_resultado_importacion(resultado: ResultadoImportacionListaDTO) -> str:
    """Arma un resumen de una linea de lo que persistio la importacion."""
    detalles: list[str] = [
        f"{len(resultado.jugadores_agregados_a_lista)} agregados a la lista",
    ]
    if resultado.jugadores_creados:
        detalles.append(f"{len(resultado.jugadores_creados)} nuevos")
    if resultado.jugadores_revinculados:
        detalles.append(f"{len(resultado.jugadores_revinculados)} revinculados")
    if resultado.jugadores_ya_en_lista:
        detalles.append(f"{len(resultado.jugadores_ya_en_lista)} ya estaban")
    if resultado.ausentes_en_archivo:
        detalles.append(f"{len(resultado.ausentes_en_archivo)} ausentes conservados")
    return f"Importación completada para {resultado.nombre_club}: {', '.join(detalles)}."


def fila_jugador_lista(jugador: JugadorDTO) -> tuple[str, str]:
    """Convierte un jugador de la lista de buena fe en las columnas de texto de la tabla."""
    anio = str(jugador.anioNacimiento) if jugador.anioNacimiento is not None else "—"
    return (jugador.nombre_completo, anio)


def crear_lista_buena_fe_view(
    page: ft.Page,
    listar_inscripciones_uc: ListarInscripcionesClubUseCase,
    listar_competencias_uc: ListarCompetenciasUseCase,
    listar_categorias_uc: ListarCategoriasUseCase,
    listar_lista_uc: ListarListaBuenaFeUseCase,
    listar_jugadores_club_uc: ListarJugadoresClubUseCase,
    agregar_jugadores_uc: AgregarJugadoresAListaBuenaFeUseCase,
    quitar_jugador_uc: QuitarJugadorDeListaBuenaFeUseCase,
    vaciar_lista_uc: VaciarListaBuenaFeUseCase,
    eliminar_inscripcion_uc: EliminarInscripcionUseCase,
    importar_lista_uc: ImportarListaBuenaFeUseCase,
    sesion: SessionManager,
    *,
    selector_archivo: ft.FilePicker | None = None,
) -> ft.View:
    """
    Arma la pantalla de listas de buena fe del club activo. Exige sesion y club activo.

    Args:
        page (ft.Page): La ventana, para navegar, confirmar acciones y redibujar.
        listar_inscripciones_uc (ListarInscripcionesClubUseCase): Inscripciones del club activo.
        listar_competencias_uc (ListarCompetenciasUseCase): Competencias para mostrar nombres y elegir destino.
        listar_categorias_uc (ListarCategoriasUseCase): Categorias para mostrar nombres y elegir destino.
        listar_lista_uc (ListarListaBuenaFeUseCase): Jugadores habilitados en la inscripcion elegida.
        listar_jugadores_club_uc (ListarJugadoresClubUseCase): Plantel actual del club activo.
        agregar_jugadores_uc (AgregarJugadoresAListaBuenaFeUseCase): Habilita varios jugadores a la vez.
        quitar_jugador_uc (QuitarJugadorDeListaBuenaFeUseCase): Quita un jugador de la lista.
        vaciar_lista_uc (VaciarListaBuenaFeUseCase): Quita todos los jugadores de la lista elegida.
        eliminar_inscripcion_uc (EliminarInscripcionUseCase): Da de baja la inscripcion y su lista 1:1.
        importar_lista_uc (ImportarListaBuenaFeUseCase): Vista previa y confirmacion de importacion (US-212).
        sesion (SessionManager): Sesion activa con club elegido.
        selector_archivo (ft.FilePicker | None): `FilePicker` inyectable en tests; en ejecucion se crea uno.

    Returns:
        ft.View: La pantalla para la ruta "/listas".
    """
    club = sesion.club_activo()
    if club is None:
        raise RuntimeError("La pantalla de listas de buena fe requiere un club activo")

    # Sin `key`: cada visita crea un FilePicker y Flet compara sus servicios por `key`. Con una fija, toma el nuevo por
    # el anterior y desde la segunda visita la ventana no dibuja esta pantalla.
    file_picker = selector_archivo if selector_archivo is not None else ft.FilePicker()

    dd_inscripcion = ft.Dropdown(label="Inscripción", options=[], width=ANCHO_FORMULARIO)
    casillas_plantel = ft.Column(key=CASILLAS_PLANTEL, spacing=0)
    casilla_todos = ft.Checkbox(label="Seleccionar todos")
    boton_agregar = ft.FilledButton("Agregar seleccionados", icon=ft.Icons.PLAYLIST_ADD)
    resultado_agregar = ft.Column(spacing=ESPACIO_CHICO)
    error_agregar = crear_etiqueta_error()
    plantel_club: list[JugadorDTO] = []
    inscripciones_actuales: dict[int, InscripcionDTO] = {}
    competencias_actuales: list[CompetenciaDTO] = []
    categorias_actuales: list[CategoriaDTO] = []
    error_tabla = crear_etiqueta_error()
    contenedor_tabla = ft.Column()
    acciones_lista = ft.Row(spacing=ESPACIO_CHICO, wrap=True)

    # Controles del flujo de importacion desde archivo (US-213).
    error_importacion = crear_etiqueta_error()
    error_confirmar_importacion = crear_etiqueta_error()
    resultado_importacion = ft.Text(value="", color=ft.Colors.PRIMARY, visible=False)
    panel_importacion = ft.Container(key=PANEL_IMPORTACION, visible=False)
    dd_imp_competencia = ft.Dropdown(label="Competencia destino", options=[], expand=True)
    dd_imp_categoria = ft.Dropdown(label="Categoría destino", options=[], expand=True)
    dd_imp_club = ft.Dropdown(label="Club destino", options=[], expand=True)
    listado_pendiente: list[ListadoJugadoresDTO] = []
    nombre_archivo_pendiente: list[str] = []

    def _boton_quitar(jugador: JugadorDTO) -> ft.TextButton:
        # Funcion aparte para que cada boton capture su propio `jugador` y no el ultimo del bucle.
        return ft.TextButton("Quitar", style=ESTILO_PELIGRO, on_click=lambda: quitar(jugador))

    def vaciar_lista() -> None:
        if not dd_inscripcion.value:
            return
        id_inscripcion = int(dd_inscripcion.value)

        def al_confirmar() -> None:
            def accion() -> None:
                if vaciar_lista_uc.ejecutar(id_inscripcion) is None:
                    raise RuntimeError("No se pudo vaciar la lista de buena fe")
                refrescar_lista()

            ejecutar_mostrando_errores(accion, error_tabla, nombre="lista_buena_fe.vaciar")
            page.update()

        pedir_confirmacion(
            page,
            "Vaciar lista de buena fe",
            "¿Querés quitar a todos los jugadores habilitados de esta lista?",
            al_confirmar,
            texto_confirmar="Vaciar lista",
            peligroso=True,
        )

    def dar_de_baja_inscripcion() -> None:
        if not dd_inscripcion.value:
            return
        id_inscripcion = int(dd_inscripcion.value)

        def al_confirmar() -> None:
            def accion() -> None:
                if not eliminar_inscripcion_uc.ejecutar(id_inscripcion):
                    raise RuntimeError("No se pudo dar de baja la inscripción")
                dd_inscripcion.value = None
                cargar_inicial()

            ejecutar_mostrando_errores(accion, error_tabla, nombre="lista_buena_fe.dar_de_baja")
            page.update()

        pedir_confirmacion(
            page,
            "Dar de baja inscripción",
            "¿Querés dar de baja esta inscripción y eliminar su lista de buena fe?",
            al_confirmar,
            texto_confirmar="Dar de baja",
            peligroso=True,
        )

    def refrescar_lista() -> None:
        """Recarga la tabla de jugadores y las acciones para la inscripcion seleccionada."""
        if not dd_inscripcion.value:
            contenedor_tabla.controls = [
                crear_tabla_datos(
                    COLUMNAS_LISTA,
                    [],
                    mensaje_vacio=SIN_INSCRIPCIONES,
                    accion_vacio=("Ir a inscripciones", lambda: page.navigate("/inscripciones")),
                    clave=TABLA_LISTA_BUENA_FE,
                )
            ]
            acciones_lista.controls = []
            _refrescar_casillas(set())
            return
        jugadores = listar_lista_uc.ejecutar(int(dd_inscripcion.value))
        _refrescar_casillas({j.id for j in jugadores})
        filas = [(*fila_jugador_lista(j), _boton_quitar(j)) for j in jugadores]
        contenedor_tabla.controls = [
            crear_tabla_datos(
                COLUMNAS_LISTA,
                filas,
                mensaje_vacio=LISTA_VACIA,
                accion_vacio=(TEXTO_BOTON_IMPORTAR, elegir_archivo),
                clave=TABLA_LISTA_BUENA_FE,
            )
        ]
        controles_acciones: list[ft.Control] = []
        if jugadores:
            controles_acciones.append(ft.TextButton("Vaciar lista", style=ESTILO_PELIGRO, on_click=vaciar_lista))
        controles_acciones.append(
            ft.TextButton("Dar de baja inscripción", style=ESTILO_PELIGRO, on_click=dar_de_baja_inscripcion)
        )
        acciones_lista.controls = controles_acciones

    def _refrescar_casillas(ids_en_lista: set[int]) -> None:
        """Una casilla por jugador del plantel que todavia no esta en la lista elegida."""
        disponibles = [j for j in plantel_club if j.id not in ids_en_lista]
        casilla_todos.value = False
        casilla_todos.visible = len(disponibles) > 1
        boton_agregar.disabled = not disponibles
        if disponibles:
            casillas_plantel.controls = [
                ft.Checkbox(label=etiqueta_jugador(j), data=j.id, on_change=lambda: _actualizar_boton())
                for j in disponibles
            ]
        else:
            texto = PLANTEL_COMPLETO if plantel_club else PLANTEL_VACIO
            casillas_plantel.controls = [ft.Text(texto, color=ft.Colors.ON_SURFACE_VARIANT)]
        _actualizar_boton()

    def _ids_marcados() -> list[int]:
        return [
            int(c.data)
            for c in casillas_plantel.controls
            if isinstance(c, ft.Checkbox) and c.value and c.data is not None
        ]

    def _actualizar_boton() -> None:
        marcados = len(_ids_marcados())
        boton_agregar.content = f"Agregar seleccionados ({marcados})" if marcados else "Agregar seleccionados"
        page.update()

    def al_marcar_todos() -> None:
        for c in casillas_plantel.controls:
            if isinstance(c, ft.Checkbox):
                c.value = bool(casilla_todos.value)
        _actualizar_boton()

    casilla_todos.on_change = al_marcar_todos

    def al_elegir_inscripcion() -> None:
        ejecutar_mostrando_errores(refrescar_lista, error_tabla, nombre="lista_buena_fe.elegir_inscripcion")
        page.update()

    dd_inscripcion.on_select = al_elegir_inscripcion

    def cargar_inicial() -> None:
        inscripciones = listar_inscripciones_uc.ejecutar(club.idClub)
        competencias = listar_competencias_uc.ejecutar()
        categorias = listar_categorias_uc.ejecutar()
        inscripciones_actuales.clear()
        for ins in inscripciones:
            inscripciones_actuales[ins.idInscripcion] = ins
        competencias_actuales[:] = competencias
        categorias_actuales[:] = categorias

        competencias_por_id = {c.idCompetencia: c for c in competencias}
        categorias_por_id = {c.idCategoria: c for c in categorias}

        dd_inscripcion.options = [
            ft.dropdown.Option(
                key=str(ins.idInscripcion),
                text=etiqueta_inscripcion(ins, competencias_por_id, categorias_por_id),
            )
            for ins in inscripciones
        ]
        if inscripciones and (dd_inscripcion.value is None or int(dd_inscripcion.value) not in inscripciones_actuales):
            dd_inscripcion.value = str(inscripciones[0].idInscripcion)

        plantel_club[:] = listar_jugadores_club_uc.ejecutar(club.idClub)
        refrescar_lista()

    def _limpiar_panel_importacion() -> None:
        listado_pendiente.clear()
        nombre_archivo_pendiente.clear()
        error_confirmar_importacion.value = ""
        panel_importacion.content = None
        panel_importacion.visible = False
        pagina_listas.visible = True

    def _id_club_destino() -> int | None:
        if dd_imp_club.value is None or dd_imp_club.value == OPCION_CLUB_ARCHIVO:
            return None
        return int(dd_imp_club.value)

    def _dibujar_panel_importacion(vista_previa: PreviewImportacionListaDTO) -> None:
        """Muestra la vista previa en lugar de las listas (AC2)."""
        listado = listado_pendiente[0]
        competencia = next(c for c in competencias_actuales if c.idCompetencia == vista_previa.id_competencia)
        categoria = next(c for c in categorias_actuales if c.idCategoria == vista_previa.id_categoria)
        panel_importacion.content = crear_pagina(
            "Importar lista de buena fe",
            [
                crear_vista_previa_lista(
                    vista_previa,
                    origen=f"{listado.club} · {listado.categoria} · {listado.competencia} ({listado.anio})",
                    selectores_destino=[
                        ft.Row([selector]) for selector in (dd_imp_competencia, dd_imp_categoria, dd_imp_club)
                    ],
                    diferencias=diferencias_destino(listado, competencia, categoria, vista_previa.nombre_club),
                    error=error_confirmar_importacion,
                    al_confirmar=confirmar_importacion,
                    al_descartar=descartar_importacion,
                    actualizar=page.update,
                )
            ],
            subtitulo=f"Vista previa de {nombre_archivo_pendiente[0]}: todavía no se guardó nada",
        )
        panel_importacion.visible = True
        pagina_listas.visible = False

    def _recalcular_preview() -> None:
        if not listado_pendiente or not dd_imp_competencia.value or not dd_imp_categoria.value:
            return

        def accion() -> None:
            vista_previa = importar_lista_uc.preview(
                listado_pendiente[0],
                int(dd_imp_competencia.value or 0),
                int(dd_imp_categoria.value or 0),
                id_club=_id_club_destino(),
            )
            _dibujar_panel_importacion(vista_previa)

        ejecutar_mostrando_errores(accion, error_confirmar_importacion, nombre="lista_buena_fe.preview_importacion")
        page.update()

    dd_imp_competencia.on_select = _recalcular_preview
    dd_imp_categoria.on_select = _recalcular_preview
    dd_imp_club.on_select = _recalcular_preview

    def cargar_archivo(ruta: Path) -> None:
        """Lee el archivo elegido y abre la vista previa de importacion (o muestra el error de formato)."""
        resultado_importacion.value = ""
        resultado_importacion.visible = False

        def accion() -> None:
            listado = leer_listado(ruta)
            if not competencias_actuales or not categorias_actuales:
                raise DatoInvalidoError("Creá al menos una competencia y una categoría antes de importar una lista.")

            listado_pendiente[:] = [listado]
            nombre_archivo_pendiente[:] = [ruta.name]

            dd_imp_competencia.options = [
                ft.dropdown.Option(key=str(c.idCompetencia), text=f"{c.nombre} ({c.anio})")
                for c in competencias_actuales
            ]
            dd_imp_categoria.options = [
                ft.dropdown.Option(key=str(c.idCategoria), text=c.nombre) for c in categorias_actuales
            ]
            dd_imp_club.options = [
                ft.dropdown.Option(key=OPCION_CLUB_ARCHIVO, text=f"Del archivo: {listado.club}"),
                ft.dropdown.Option(key=str(club.idClub), text=f"Club activo: {club.nombre}"),
            ]

            inscripcion_sel = inscripciones_actuales.get(int(dd_inscripcion.value)) if dd_inscripcion.value else None
            if inscripcion_sel is not None:
                dd_imp_competencia.value = str(inscripcion_sel.idCompetencia)
                dd_imp_categoria.value = str(inscripcion_sel.idCategoria)
            else:
                dd_imp_competencia.value = str(competencias_actuales[0].idCompetencia)
                dd_imp_categoria.value = str(categorias_actuales[0].idCategoria)
            dd_imp_club.value = OPCION_CLUB_ARCHIVO

            vista_previa = importar_lista_uc.preview(
                listado,
                int(dd_imp_competencia.value),
                int(dd_imp_categoria.value),
                id_club=_id_club_destino(),
            )
            _dibujar_panel_importacion(vista_previa)

        ejecutar_mostrando_errores(accion, error_importacion, nombre="lista_buena_fe.leer_archivo")
        if error_importacion.value:
            _limpiar_panel_importacion()
        page.update()

    async def elegir_archivo() -> None:
        """Abre el selector nativo filtrado por las extensiones de `LECTORES_LISTADO` (AC1)."""
        archivos = await file_picker.pick_files(
            dialog_title="Importar lista de buena fe",
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=extensiones_listado(),
            allow_multiple=False,
        )
        if not archivos or not archivos[0].path:
            return
        cargar_archivo(Path(archivos[0].path))

    def confirmar_importacion(resoluciones: dict[int, int | None], repetidos_son_otros: list[int]) -> None:
        """Confirma la importacion con las resoluciones de ambiguos elegidas y refresca la pantalla (AC2)."""
        if not listado_pendiente or not dd_imp_competencia.value or not dd_imp_categoria.value:
            return

        def accion() -> None:
            resultado = importar_lista_uc.confirmar(
                listado_pendiente[0],
                int(dd_imp_competencia.value or 0),
                int(dd_imp_categoria.value or 0),
                resoluciones_ambiguos=resoluciones,
                id_club=_id_club_destino(),
                repetidos_son_otros=repetidos_son_otros,
            )
            _limpiar_panel_importacion()
            resultado_importacion.value = _resumen_resultado_importacion(resultado)
            resultado_importacion.visible = True
            if resultado.id_club == club.idClub:
                dd_inscripcion.value = str(resultado.id_inscripcion)
            cargar_inicial()

        ejecutar_mostrando_errores(accion, error_confirmar_importacion, nombre="lista_buena_fe.confirmar_importacion")
        page.update()

    def descartar_importacion() -> None:
        """Cierra la vista previa sin guardar nada (AC2)."""
        _limpiar_panel_importacion()
        page.update()

    boton_importar = ft.OutlinedButton(
        TEXTO_BOTON_IMPORTAR,
        icon=ft.Icons.UPLOAD_FILE,
        on_click=elegir_archivo,
    )

    def agregar() -> None:
        def accion() -> None:
            resultado_agregar.controls = []
            if not dd_inscripcion.value:
                raise DatoInvalidoError("Elegí una inscripción")
            resultado = agregar_jugadores_uc.ejecutar(
                AgregarJugadoresListaDTO(idInscripcion=int(dd_inscripcion.value), idJugadores=_ids_marcados())
            )
            nombres = {j.id: j.nombre_completo for j in plantel_club}
            if resultado.agregados:
                n = len(resultado.agregados)
                aviso = "Se agregó 1 jugador a la lista." if n == 1 else f"Se agregaron {n} jugadores a la lista."
                resultado_agregar.controls.append(ft.Text(aviso, color=ft.Colors.PRIMARY))
            for rechazado in resultado.rechazados:
                nombre = nombres.get(rechazado.idJugador, f"Jugador {rechazado.idJugador}")
                resultado_agregar.controls.append(ft.Text(f"{nombre}: {rechazado.motivo}", color=ft.Colors.ERROR))
            refrescar_lista()

        ejecutar_mostrando_errores(accion, error_agregar, nombre="lista_buena_fe.agregar")
        page.update()

    boton_agregar.on_click = agregar

    def quitar(jugador: JugadorDTO) -> None:
        def accion() -> None:
            if not dd_inscripcion.value:
                raise DatoInvalidoError("Elegí una inscripción")
            resultado = quitar_jugador_uc.ejecutar(
                QuitarJugadorListaDTO(idInscripcion=int(dd_inscripcion.value), idJugador=jugador.id)
            )
            if resultado is None:
                raise RuntimeError("Quitar el jugador de la lista no devolvio confirmacion (fallo al borrar)")
            refrescar_lista()

        ejecutar_mostrando_errores(accion, error_tabla, nombre="lista_buena_fe.quitar")
        page.update()

    lateral = ft.Column(
        [
            ft.Text("Habilitar jugadores del plantel", weight=ft.FontWeight.W_600),
            casilla_todos,
            casillas_plantel,
            error_agregar,
            boton_agregar,
            resultado_agregar,
        ],
        spacing=ESPACIO_CHICO,
        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
    )

    pagina_listas = crear_pagina(
        "Torneos · Listas de buena fe",
        [
            crear_subnav_torneos(page, "/listas"),
            ft.Row(
                [dd_inscripcion, boton_importar],
                spacing=ESPACIO,
                run_spacing=ESPACIO_CHICO,
                wrap=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            error_importacion,
            resultado_importacion,
            ft.Text("Jugadores habilitados", weight=ft.FontWeight.W_600),
            contenedor_tabla,
            acciones_lista,
            error_tabla,
        ],
        lateral=lateral,
    )
    cargar_inicial()
    contenido = ft.Column(
        [pagina_listas, panel_importacion], spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH
    )
    vista = crear_vista_interna(page, sesion, "/listas", contenido)
    # En Flet 1.1.3 FilePicker se auto-registra en el ServiceRegistry de la pagina al instanciarse;
    # adjuntarlo a `vista.services` (y no a `page.services`) evita tocar `page.views[0]` durante el render
    # y mantiene su referencia fuerte atada al ciclo de vida de esta vista.
    vista.services.append(file_picker)
    return vista
