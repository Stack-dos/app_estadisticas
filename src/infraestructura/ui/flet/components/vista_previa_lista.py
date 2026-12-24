"""Vista previa de la importacion de una lista de buena fe (US-213), ordenada segun lo que hay que decidir.

De arriba hacia abajo: a donde va (con un aviso si no parece el destino del archivo), cuantos jugadores hay de
cada tipo, los nombres por resolver, los nombres repetidos en el archivo (F07), los botones y el detalle de los
jugadores. Los botones van antes del detalle para no tener que recorrer toda la lista hasta encontrarlos.
"""

from collections.abc import Callable, Sequence

import flet as ft

from aplicacion.dtos.categoria_dto import CategoriaDTO
from aplicacion.dtos.competencia_dto import CompetenciaDTO
from aplicacion.dtos.ingest_dto import (
    CandidatoAmbiguoDTO,
    JugadorAmbiguoImportacionDTO,
    JugadorExistenteImportacionDTO,
    JugadorRepetidoImportacionDTO,
    ListadoJugadoresDTO,
    PreviewImportacionListaDTO,
)
from aplicacion.dtos.jugador_dto import JugadorDTO
from infraestructura.ui.flet.components.tabla_datos import crear_tabla_datos
from infraestructura.ui.flet.estilo import ESPACIO, ESPACIO_CHICO, RADIO
from utils import normalizar_texto

TEXTO_BOTON_CONFIRMAR_IMPORTACION = "Confirmar importación"
TEXTO_BOTON_DESCARTAR_IMPORTACION = "Descartar"
OPCION_OTRO_JUGADOR = "__otro__"
TABLA_VISTA_PREVIA = "tabla_vista_previa_lista"
COLUMNAS_VISTA_PREVIA = ("Jugador", "Qué va a pasar")


def etiqueta_jugador(jugador: JugadorDTO) -> str:
    """Nombre del jugador, con el año de nacimiento si se conoce."""
    if jugador.anioNacimiento is None:
        return jugador.nombre_completo
    return f"{jugador.nombre_completo} ({jugador.anioNacimiento})"


def diferencias_destino(
    listado: ListadoJugadoresDTO, competencia: CompetenciaDTO, categoria: CategoriaDTO, nombre_club: str
) -> list[str]:
    """
    Compara el titulo del archivo con el destino elegido, sin contar mayusculas ni tildes.

    Es solo un aviso: Gesdeportiva nombra distinto la misma categoria (`INFANTILES MIXTO` y `U13MX`), asi que una
    diferencia no siempre es un error.

    Returns:
        list[str]: Una frase por cada dato que no coincide. Vacia si coincide todo.
    """
    pares = (
        ("club", listado.club, nombre_club),
        ("competencia", listado.competencia, competencia.nombre),
        ("año", listado.anio, str(competencia.anio)),
        ("categoría", listado.categoria, categoria.nombre),
    )
    return [
        f"{dato}: el archivo dice «{del_archivo}» y elegiste «{elegido}»"
        for dato, del_archivo, elegido in pares
        if normalizar_texto(del_archivo) != normalizar_texto(elegido)
    ]


def crear_vista_previa_lista(
    vista_previa: PreviewImportacionListaDTO,
    *,
    origen: str,
    selectores_destino: Sequence[ft.Control],
    diferencias: Sequence[str],
    error: ft.Text,
    al_confirmar: Callable[[dict[int, int | None], list[int]], None],
    al_descartar: Callable[[], None],
    actualizar: Callable[[], None],
) -> ft.Column:
    """
    Arma la vista previa. "Confirmar importación" queda deshabilitado hasta resolver todos los ambiguos.

    Args:
        vista_previa (PreviewImportacionListaDTO): Lo que devolvio `preview()`.
        origen (str): Lo que dice el titulo del archivo.
        selectores_destino (Sequence[ft.Control]): Desplegables de competencia, categoria y club.
        diferencias (Sequence[str]): Lo que devolvio `diferencias_destino`.
        error (ft.Text): Donde la pantalla muestra los errores de la importacion.
        al_confirmar (Callable): Recibe la eleccion de cada ambiguo (`indice -> idJugador`, None = es otro) y los
            indices de los repetidos marcados como otro jugador.
        al_descartar (Callable): Cierra la vista previa sin guardar.
        actualizar (Callable): Redibuja la ventana despues de elegir un ambiguo o marcar un repetido.

    Returns:
        ft.Column: La vista previa completa.
    """
    desplegables = {ambiguo.indice: _desplegable_ambiguo(ambiguo) for ambiguo in vista_previa.ambiguos}
    casillas = {repetido.indice: _casilla_repetido(repetido) for repetido in vista_previa.repetidos}
    estado = ft.Text(weight=ft.FontWeight.W_600)
    por_resolver = ft.Text(color=ft.Colors.ON_TERTIARY_CONTAINER, weight=ft.FontWeight.W_600)
    boton_confirmar = ft.FilledButton(
        TEXTO_BOTON_CONFIRMAR_IMPORTACION,
        icon=ft.Icons.CHECK,
        on_click=lambda: al_confirmar(resoluciones(), repetidos_son_otros()),
    )

    def resoluciones() -> dict[int, int | None]:
        return {
            indice: None if dd.value == OPCION_OTRO_JUGADOR else int(dd.value)
            for indice, dd in desplegables.items()
            if dd.value is not None
        }

    def repetidos_son_otros() -> list[int]:
        return [indice for indice, casilla in casillas.items() if casilla.value]

    def refrescar_estado() -> None:
        elegidos = resoluciones()
        faltan = len(desplegables) - len(elegidos)
        boton_confirmar.disabled = faltan > 0
        por_resolver.value = f"{faltan} por resolver"
        if faltan:
            estado.value = f"Falta resolver {_contar(faltan, 'nombre', 'nombres')}"
        else:
            estado.value = _texto_agregados(_cantidad_a_agregar(vista_previa, elegidos) + len(repetidos_son_otros()))

    def al_elegir() -> None:
        refrescar_estado()
        actualizar()

    for dd in desplegables.values():
        dd.on_select = al_elegir
    for casilla in casillas.values():
        casilla.on_change = al_elegir
    refrescar_estado()

    partes: list[ft.Control] = [
        ft.Text(f"El archivo es de: {origen}", color=ft.Colors.ON_SURFACE_VARIANT),
        _seccion("Se carga en"),
        ft.ResponsiveRow(
            [ft.Container(selector, col={"sm": 12, "md": 4}) for selector in selectores_destino],
            spacing=ESPACIO_CHICO,
            run_spacing=ESPACIO_CHICO,
        ),
    ]
    if diferencias:
        partes.append(
            _aviso(
                ft.Icons.WARNING_AMBER,
                ["Revisá el destino antes de confirmar:", *(f"• {d}" for d in diferencias)],
                fondo=ft.Colors.TERTIARY_CONTAINER,
                color=ft.Colors.ON_TERTIARY_CONTAINER,
            )
        )
    if creaciones := _textos_creaciones(vista_previa):
        partes.append(
            _aviso(
                ft.Icons.INFO_OUTLINE,
                creaciones,
                fondo=ft.Colors.SURFACE_CONTAINER_LOW,
                color=ft.Colors.ON_SURFACE,
            )
        )
    partes.append(_contadores(vista_previa, por_resolver))
    if vista_previa.ambiguos:
        partes.append(_seccion("Por resolver: hay más de un jugador posible"))
        partes.extend(_fila_ambiguo(a, desplegables[a.indice]) for a in vista_previa.ambiguos)
    if casillas:
        # Un nombre que aparece dos veces no se descarta en silencio: el entrenador decide si es otro chico (F07)
        partes += [
            _seccion(f"Repetidos en el archivo ({len(casillas)})"),
            ft.Text("Si no marcás nada, cada nombre se carga una sola vez.", color=ft.Colors.ON_SURFACE_VARIANT),
            *casillas.values(),
        ]
    partes += [
        ft.Row(
            [
                boton_confirmar,
                ft.TextButton(TEXTO_BOTON_DESCARTAR_IMPORTACION, on_click=al_descartar),
                estado,
            ],
            spacing=ESPACIO,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        error,
        crear_tabla_datos(
            COLUMNAS_VISTA_PREVIA,
            _filas_jugadores(vista_previa),
            mensaje_vacio="No hay otros jugadores en el archivo.",
            clave=TABLA_VISTA_PREVIA,
        ),
    ]
    if vista_previa.ausentes_en_archivo:
        partes.append(_plegable_ausentes(vista_previa.ausentes_en_archivo))
    return ft.Column(partes, spacing=ESPACIO)


def _contar(cantidad: int, singular: str, plural: str) -> str:
    return f"{cantidad} {singular if cantidad == 1 else plural}"


def _texto_agregados(cantidad: int) -> str:
    if cantidad == 0:
        return "No hay jugadores para agregar"
    return f"Se {'agrega' if cantidad == 1 else 'agregan'} {_contar(cantidad, 'jugador', 'jugadores')} a la lista"


def _cantidad_a_agregar(vista_previa: PreviewImportacionListaDTO, elegidos: dict[int, int | None]) -> int:
    """Cuantos jugadores entran a la lista: los nuevos y los conocidos que todavia no estan en ella."""
    ids = {e.jugador.id for e in vista_previa.existentes if not e.ya_en_lista}
    altas = len(vista_previa.nuevos)
    for ambiguo in vista_previa.ambiguos:
        elegido = elegidos[ambiguo.indice]
        if elegido is None:
            altas += 1
        elif not any(c.jugador.id == elegido and c.ya_en_lista for c in ambiguo.candidatos):
            ids.add(elegido)
    return altas + len(ids)


def _textos_creaciones(vista_previa: PreviewImportacionListaDTO) -> list[str]:
    textos = []
    if vista_previa.creara_club:
        textos.append(f"Se creará el club '{vista_previa.nombre_club}' (sin vínculo con tu usuario).")
    if vista_previa.habilitara_categoria:
        textos.append("Se habilitará esta categoría en la competencia seleccionada.")
    if vista_previa.creara_inscripcion:
        textos.append("Se creará la inscripción del club y su lista de buena fe.")
    return textos


def _seccion(titulo: str) -> ft.Text:
    return ft.Text(titulo, weight=ft.FontWeight.W_600)


def _aviso(icono: ft.IconData, lineas: Sequence[str], *, fondo: ft.Colors, color: ft.Colors) -> ft.Container:
    return ft.Container(
        ft.Row(
            [
                ft.Icon(icono, color=color),
                ft.Column([ft.Text(linea, color=color) for linea in lineas], spacing=0, expand=True),
            ],
            spacing=ESPACIO_CHICO,
            vertical_alignment=ft.CrossAxisAlignment.START,
        ),
        bgcolor=fondo,
        border_radius=RADIO,
        padding=ESPACIO,
    )


def _contadores(vista_previa: PreviewImportacionListaDTO, por_resolver: ft.Text) -> ft.Row:
    """Una etiqueta por tipo de jugador; `por_resolver` solo aparece si habia alguno y baja al resolverlos."""
    nuevos = _contar(len(vista_previa.nuevos), "nuevo", "nuevos")
    existentes = _contar(len(vista_previa.existentes), "existente", "existentes")
    negrita = ft.FontWeight.W_600
    etiquetas = [
        (ft.Text(nuevos, color=ft.Colors.ON_PRIMARY_CONTAINER, weight=negrita), ft.Colors.PRIMARY_CONTAINER),
        (ft.Text(existentes, color=ft.Colors.ON_SECONDARY_CONTAINER, weight=negrita), ft.Colors.SECONDARY_CONTAINER),
    ]
    if vista_previa.ambiguos:
        etiquetas.insert(0, (por_resolver, ft.Colors.TERTIARY_CONTAINER))
    return ft.Row(
        [
            ft.Container(
                texto,
                bgcolor=fondo,
                border_radius=RADIO,
                padding=ft.Padding.symmetric(horizontal=ESPACIO, vertical=ESPACIO_CHICO),
            )
            for texto, fondo in etiquetas
        ],
        spacing=ESPACIO_CHICO,
        wrap=True,
    )


def _etiqueta_candidato(candidato: CandidatoAmbiguoDTO) -> str:
    """Describe un candidato ambiguo con los datos necesarios para distinguirlo de sus homonimos."""
    partes = [etiqueta_jugador(candidato.jugador)]
    partes.append("plantel actual" if candidato.tiene_vinculo_vigente else "desvinculado")
    if candidato.ya_en_lista:
        partes.append("ya en lista")
    return " · ".join(partes)


def _desplegable_ambiguo(ambiguo: JugadorAmbiguoImportacionDTO) -> ft.Dropdown:
    opciones = [ft.dropdown.Option(key=str(c.jugador.id), text=_etiqueta_candidato(c)) for c in ambiguo.candidatos]
    opciones.append(
        ft.dropdown.Option(
            key=OPCION_OTRO_JUGADOR,
            text=f"Es otro jugador (dar de alta a {ambiguo.nombre} {ambiguo.apellido})",
        )
    )
    return ft.Dropdown(key=f"ambiguo_{ambiguo.indice}", label="¿Quién es?", options=opciones, expand=True)


def _casilla_repetido(repetido: JugadorRepetidoImportacionDTO) -> ft.Checkbox:
    return ft.Checkbox(
        key=f"repetido_{repetido.indice}",
        label=f"{repetido.nombre_completo} (fila {repetido.indice + 1}) es otro jugador con el mismo nombre",
    )


def _fila_ambiguo(ambiguo: JugadorAmbiguoImportacionDTO, desplegable: ft.Dropdown) -> ft.ResponsiveRow:
    return ft.ResponsiveRow(
        [
            ft.Container(ft.Text(ambiguo.nombre_original), col={"sm": 12, "md": 4}),
            ft.Container(ft.Row([desplegable]), col={"sm": 12, "md": 8}),
        ],
        spacing=ESPACIO_CHICO,
        run_spacing=ESPACIO_CHICO,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def _filas_jugadores(vista_previa: PreviewImportacionListaDTO) -> list[tuple[str, ft.Control]]:
    """Los nuevos y los existentes juntos, en el orden del archivo."""
    filas = [
        (n.indice, n.nombre_completo, _estado(ft.Icons.PERSON_ADD, "Nuevo: se da de alta y se agrega", resaltar=True))
        for n in vista_previa.nuevos
    ]
    filas += [(e.indice, etiqueta_jugador(e.jugador), _estado_existente(e)) for e in vista_previa.existentes]
    return [(nombre, estado) for _, nombre, estado in sorted(filas, key=lambda fila: fila[0])]


def _estado_existente(existente: JugadorExistenteImportacionDTO) -> ft.Row:
    if existente.requiere_revincular:
        destino = "ya está en la lista" if existente.ya_en_lista else "se agrega a la lista"
        return _estado(ft.Icons.LINK, f"Existente: se vuelve a vincular al club y {destino}", resaltar=True)
    if existente.ya_en_lista:
        return _estado(ft.Icons.CHECK, "Ya está en la lista", resaltar=False)
    return _estado(ft.Icons.PLAYLIST_ADD, "Existente: se agrega a la lista", resaltar=True)


def _estado(icono: ft.IconData, texto: str, *, resaltar: bool) -> ft.Row:
    """Icono y texto: lo que va a cambiar en color principal, lo que queda igual en gris."""
    color = ft.Colors.PRIMARY if resaltar else ft.Colors.ON_SURFACE_VARIANT
    return ft.Row([ft.Icon(icono, color=color), ft.Text(texto, color=color)], spacing=ESPACIO_CHICO)


def _plegable_ausentes(ausentes: Sequence[JugadorDTO]) -> ft.ExpansionTile:
    forma = ft.RoundedRectangleBorder(radius=RADIO)
    return ft.ExpansionTile(
        title=ft.Text(f"En la lista actual pero no en el archivo ({len(ausentes)}): no se quitan"),
        controls=[ft.Text(etiqueta_jugador(j), color=ft.Colors.ON_SURFACE_VARIANT) for j in ausentes],
        controls_padding=ft.Padding.symmetric(horizontal=ESPACIO, vertical=ESPACIO_CHICO),
        expanded_alignment=ft.Alignment.CENTER_LEFT,
        expanded_cross_axis_alignment=ft.CrossAxisAlignment.START,
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        collapsed_bgcolor=ft.Colors.SURFACE_CONTAINER_LOW,
        shape=forma,
        collapsed_shape=forma,
    )
