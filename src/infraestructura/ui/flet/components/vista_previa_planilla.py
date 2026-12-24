"""Vista previa de la importacion de una planilla de partido (US-217), ordenada segun lo que hay que decidir.

De arriba hacia abajo: a donde va (fecha, competencia, categoria, invertir), los avisos (destino distinto del
archivo, diferencias contra `TOTALES`, partido ya cargado, que se va a crear), los nombres por resolver de cada
equipo, los puntos por cuarto, los botones y, al final, el boxscore tal como se leyo.

No guarda nada ni llama a casos de uso: recibe lo que devolvio `preview()` y avisa con callbacks. Asi la
pantalla de la US-207 lo repite por cada archivo de una tanda.
"""

from collections.abc import Callable, Sequence

import flet as ft

from aplicacion.dtos.categoria_dto import CategoriaDTO
from aplicacion.dtos.competencia_dto import CompetenciaDTO
from aplicacion.dtos.ingest_dto import (
    EquipoPlanillaDTO,
    FilaPlanillaDTO,
    PlanillaPartidoDTO,
    PreviewImportacionListaDTO,
    PreviewImportacionPartidoDTO,
)
from infraestructura.ui.flet.components.planilla_boxscore import COLUMNAS_PLANILLA
from infraestructura.ui.flet.components.tabla_datos import crear_tabla_datos
from infraestructura.ui.flet.components.vista_previa_lista import (
    OPCION_OTRO_JUGADOR,
    aviso,
    desplegable_ambiguo,
    fila_ambiguo,
)
from infraestructura.ui.flet.estilo import ESPACIO, ESPACIO_CHICO
from utils import normalizar_texto

TEXTO_BOTON_CONFIRMAR_PLANILLA = "Confirmar importación"
TEXTO_BOTON_DESCARTAR_PLANILLA = "Descartar"
# Los mismos encabezados que la carga manual (US-108), con los puntos, que la planilla trae ya calculados.
COLUMNAS_BOXSCORE = (
    ("minutos", "Min"),
    ("puntos", "PTS"),
    *((campo, titulo) for campo, titulo, _ in COLUMNAS_PLANILLA if campo != "minutosJugados"),
)

Resoluciones = dict[int, int | None]


def sugerir_destino(
    planilla: PlanillaPartidoDTO, competencias: Sequence[CompetenciaDTO], categorias: Sequence[CategoriaDTO]
) -> tuple[CompetenciaDTO, CategoriaDTO]:
    """
    Elige la competencia y la categoria de la app que coinciden con el titulo, sin contar mayusculas ni tildes.

    La competencia tiene que coincidir en nombre y año; si ninguna coincide en los dos, alcanza con el nombre. Si
    no hay coincidencia, va la primera de cada lista: es solo una sugerencia, el usuario la confirma.

    Raises:
        IndexError: Si alguna de las dos listas esta vacia (la pantalla lo controla antes).
    """
    nombre = normalizar_texto(planilla.competencia)
    mismo_nombre = [c for c in competencias if normalizar_texto(c.nombre) == nombre]
    competencia = next((c for c in mismo_nombre if str(c.anio) == planilla.anio), None) or next(
        iter(mismo_nombre), competencias[0]
    )
    categoria = next(
        (c for c in categorias if normalizar_texto(c.nombre) == normalizar_texto(planilla.categoria)), categorias[0]
    )
    return competencia, categoria


def diferencias_destino_planilla(
    planilla: PlanillaPartidoDTO, competencia: CompetenciaDTO, categoria: CategoriaDTO
) -> list[str]:
    """Compara el titulo de la planilla con el destino elegido. Es solo un aviso, como en la US-213."""
    pares = (
        ("competencia", planilla.competencia, competencia.nombre),
        ("año", planilla.anio, str(competencia.anio)),
        ("categoría", planilla.categoria, categoria.nombre),
    )
    return [
        f"{dato}: el archivo dice «{del_archivo}» y elegiste «{elegido}»"
        for dato, del_archivo, elegido in pares
        if normalizar_texto(del_archivo) != normalizar_texto(elegido)
    ]


def minutos_texto(minutos: float) -> str:
    """`13.4833` -> `13:29`, como lo muestra Gesdeportiva."""
    segundos = round(minutos * 60)
    return f"{segundos // 60}:{segundos % 60:02d}"


def crear_vista_previa_planilla(
    planilla: PlanillaPartidoDTO,
    vista_previa: PreviewImportacionPartidoDTO,
    *,
    invertir: bool,
    selectores: Sequence[ft.Control],
    diferencias_destino: Sequence[str],
    cuartos: ft.Control,
    error: ft.Text,
    al_confirmar: Callable[[Resoluciones, Resoluciones], None],
    al_descartar: Callable[[], None],
    actualizar: Callable[[], None],
) -> ft.Column:
    """
    Arma la vista previa. "Confirmar importación" queda deshabilitado mientras falte resolver un ambiguo, la
    planilla no coincida con `TOTALES` o el partido ya este cargado.

    Args:
        planilla (PlanillaPartidoDTO): La planilla leida, para mostrar el boxscore tal como vino.
        vista_previa (PreviewImportacionPartidoDTO): Lo que devolvio `preview()`, con la inversion ya aplicada.
        invertir (bool): Si el local es el segundo club del titulo (ordena las tablas del boxscore).
        selectores (Sequence[ft.Control]): Fecha, competencia, categoria e invertir; viven en la pantalla para que
            no se pierda lo elegido al redibujar.
        diferencias_destino (Sequence[str]): Lo que devolvio `diferencias_destino_planilla`.
        cuartos (ft.Control): El bloque de puntos por cuarto; tambien vive en la pantalla.
        error (ft.Text): Donde la pantalla muestra los errores de la importacion.
        al_confirmar (Callable): Recibe los ambiguos resueltos del local y del visitante (`indice -> idJugador`,
            None = es otro jugador).
        al_descartar (Callable): Cierra la vista previa sin guardar.
        actualizar (Callable): Redibuja la ventana despues de elegir un ambiguo.

    Returns:
        ft.Column: La vista previa completa.
    """
    local, visitante = (planilla.visitante, planilla.local) if invertir else (planilla.local, planilla.visitante)
    desplegables = {
        lado: _desplegables(preview, lado)
        for lado, preview in (("local", vista_previa.local), ("visitante", vista_previa.visitante))
    }
    bloqueos = _bloqueos(vista_previa)
    estado = ft.Text(weight=ft.FontWeight.W_600)
    boton_confirmar = ft.FilledButton(
        TEXTO_BOTON_CONFIRMAR_PLANILLA,
        icon=ft.Icons.CHECK,
        on_click=lambda: al_confirmar(_elegidos(desplegables["local"]), _elegidos(desplegables["visitante"])),
    )

    def refrescar_estado() -> None:
        faltan = sum(len(dds) - len(_elegidos(dds)) for dds in desplegables.values())
        boton_confirmar.disabled = bool(bloqueos) or faltan > 0
        if bloqueos:
            estado.value = "No se puede importar"
        elif faltan:
            estado.value = f"Falta resolver {faltan} {'nombre' if faltan == 1 else 'nombres'}"
        else:
            estado.value = "Lista para importar"

    def al_elegir() -> None:
        refrescar_estado()
        actualizar()

    for dds in desplegables.values():
        for dd in dds.values():
            dd.on_select = al_elegir
    refrescar_estado()

    partes: list[ft.Control] = [
        ft.Text(
            f"El archivo es de: {planilla.local.club} vs {planilla.visitante.club} · {planilla.categoria} · "
            f"{planilla.competencia} ({planilla.anio})",
            color=ft.Colors.ON_SURFACE_VARIANT,
        ),
        _seccion("Se carga en"),
        ft.ResponsiveRow(
            [ft.Container(selector, col={"sm": 12, "md": 6, "lg": 3}) for selector in selectores],
            spacing=ESPACIO_CHICO,
            run_spacing=ESPACIO_CHICO,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        ft.Text(f"Local: {local.club} · Visitante: {visitante.club}", weight=ft.FontWeight.W_600),
    ]
    if bloqueos:
        partes.append(
            aviso(ft.Icons.ERROR_OUTLINE, bloqueos, fondo=ft.Colors.ERROR_CONTAINER, color=ft.Colors.ON_ERROR_CONTAINER)
        )
    if diferencias_destino:
        partes.append(
            aviso(
                ft.Icons.WARNING_AMBER,
                ["Revisá el destino antes de confirmar:", *(f"• {d}" for d in diferencias_destino)],
                fondo=ft.Colors.TERTIARY_CONTAINER,
                color=ft.Colors.ON_TERTIARY_CONTAINER,
            )
        )
    if creaciones := _textos_creaciones(vista_previa):
        partes.append(
            aviso(ft.Icons.INFO_OUTLINE, creaciones, fondo=ft.Colors.SURFACE_CONTAINER_LOW, color=ft.Colors.ON_SURFACE)
        )
    for lado, preview in (("local", vista_previa.local), ("visitante", vista_previa.visitante)):
        if preview.ambiguos:
            partes.append(_seccion(f"Por resolver en {preview.nombre_club}: hay más de un jugador posible"))
            partes.extend(fila_ambiguo(a, desplegables[lado][a.indice]) for a in preview.ambiguos)
    partes += [
        cuartos,
        ft.Row(
            [boton_confirmar, ft.TextButton(TEXTO_BOTON_DESCARTAR_PLANILLA, on_click=al_descartar), estado],
            spacing=ESPACIO,
            wrap=True,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        error,
        _seccion("Boxscore tal como se leyó"),
        _tabla_boxscore(local, "local"),
        _tabla_boxscore(visitante, "visitante"),
    ]
    return ft.Column(partes, spacing=ESPACIO)


def _desplegables(preview: PreviewImportacionListaDTO, lado: str) -> dict[int, ft.Dropdown]:
    desplegables = {}
    for ambiguo in preview.ambiguos:
        dd = desplegable_ambiguo(ambiguo)
        dd.key = f"ambiguo_{lado}_{ambiguo.indice}"  # los dos equipos pueden tener un ambiguo en la misma fila
        desplegables[ambiguo.indice] = dd
    return desplegables


def _elegidos(desplegables: dict[int, ft.Dropdown]) -> Resoluciones:
    return {
        indice: None if dd.value == OPCION_OTRO_JUGADOR else int(dd.value)
        for indice, dd in desplegables.items()
        if dd.value is not None
    }


def _bloqueos(vista_previa: PreviewImportacionPartidoDTO) -> list[str]:
    """Lo que hace que `confirmar()` rechace la planilla: se avisa antes de que el usuario lo intente (AC3)."""
    lineas = []
    if vista_previa.diferencias:
        lineas.append("La planilla no coincide con su fila TOTALES y no se puede importar:")
        lineas += [
            f"• {d.equipo}, columna {d.columna}: suma {d.suma:g}, TOTALES {d.total:g}" for d in vista_previa.diferencias
        ]
    if vista_previa.ya_cargado:
        lineas.append("Este partido ya está cargado: mismos clubes, fecha, competencia y categoría.")
    return lineas


def _textos_creaciones(vista_previa: PreviewImportacionPartidoDTO) -> list[str]:
    textos = []
    for preview in (vista_previa.local, vista_previa.visitante):
        if preview.creara_club:
            textos.append(f"Se creará el club «{preview.nombre_club}» (sin vínculo con tu usuario).")
        if preview.creara_inscripcion:
            textos.append(f"Se inscribirá a «{preview.nombre_club}» con su lista de buena fe.")
    if vista_previa.local.habilitara_categoria or vista_previa.visitante.habilitara_categoria:
        textos.append("Se habilitará esta categoría en la competencia elegida.")
    if nuevos := len(vista_previa.local.nuevos) + len(vista_previa.visitante.nuevos):
        textos.append(f"Jugadores que se dan de alta: {nuevos}.")
    return textos


def _seccion(titulo: str) -> ft.Text:
    return ft.Text(titulo, weight=ft.FontWeight.W_600)


def _fila(fila: FilaPlanillaDTO) -> tuple[str, ...]:
    return (
        fila.nombre,
        *(
            minutos_texto(fila.minutos) if campo == "minutos" else str(getattr(fila, campo))
            for campo, _ in COLUMNAS_BOXSCORE
        ),
    )


def _tabla_boxscore(equipo: EquipoPlanillaDTO, lado: str) -> ft.Column:
    titulos = tuple(titulo for _, titulo in COLUMNAS_BOXSCORE)
    return ft.Column(
        [
            ft.Text(equipo.club, weight=ft.FontWeight.W_600, color=ft.Colors.ON_SURFACE_VARIANT),
            crear_tabla_datos(
                ("Jugador", *titulos),
                [*(_fila(f) for f in equipo.jugadores), _fila(equipo.totales)],
                numericas=titulos,
                clave=f"boxscore_{lado}",
            ),
        ],
        spacing=ESPACIO_CHICO,
    )
