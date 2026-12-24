"""Lo comun a los lectores de la planilla de partido de Gesdeportiva: el Excel (US-201) y el PDF (US-214).

En los dos formatos los valores vienen como texto; aca se convierten, asi dan exactamente el mismo resultado.
"""

import re
from collections.abc import Iterable, Sequence
from typing import NamedTuple

from aplicacion.dtos.ingest_dto import EquipoPlanillaDTO, FilaPlanillaDTO, PlanillaPartidoDTO
from dominio.exceptions import FormatoArchivoInvalidoError
from infraestructura.ingest.listado_jugadores import PARTES_TITULO, limpiar, partir_titulo
from utils import normalizar_texto

INICIO_TITULO = "Estadísticas"
SEPARADOR_CLUBES = " vs "
FORMATO_TITULO = "Estadísticas - LOCAL vs VISITANTE - CATEGORÍA - CIUDAD - COMPETENCIA - TEMPORADA - ORGANIZADOR - AÑO"
ERROR_SIN_TITULO = f"No se encontró el título de la planilla (debe empezar con '{INICIO_TITULO}')."

# Las dos filas que encabezan el bloque de cada equipo. Se exigen completas y en orden porque `A/I` se repite
# (2P, 3P y TL) y `TC` es tiro de campo en los grupos y tapon convertido en los encabezados.
GRUPOS = ("TC 2P", "TC 3P", "TL", "Rebotes", "TAP", "FAL")
ENCABEZADOS = (
    "Num.",
    "Nombre",
    "MIN",
    "PTS",
    "A/I",
    "%",
    "A/I",
    "%",
    "A/I",
    "%",
    "DEF",
    "OF",
    "Tot.",
    "AST",
    "REC",
    "PER",
    "TC",
    "TR",
    "FC",
    "FR",
    "VAL",
    "+/-",
)
# Los Excel de la CABB de 2024 nombran distinto las columnas y no traen `+/-`. Las 20 primeras significan lo
# mismo en los dos formatos: es lo unico que lee `armar_fila`.
ENCABEZADOS_2024 = (
    "Num.",
    "Nombre",
    "Min",
    "PTS",
    "A/I",
    "%",
    "A/I",
    "%",
    "A/I",
    "%",
    "Def.",
    "Ofe.",
    "Tot.",
    "AS",
    "REC",
    "PÉR",
    "Com.",
    "Rec.",
    "Com.",
    "Rec.",
    "V",
)
FORMATOS_ENCABEZADOS = (ENCABEZADOS, ENCABEZADOS_2024)
COLUMNAS_LEIDAS = 20
NOMBRE_TOTALES = "TOTALES"

# En las dos: \d es un digito, + es "uno o mas", y cada par de parentesis guarda un numero (partes[1], partes[2]).
# `mm:ss`: minutos de cualquier largo (TOTALES trae 200:00), dos puntos y segundos de 00 a 59
# ([0-5] es la decena y \d la unidad, asi 16:60 no pasa).
FORMATO_MINUTOS = re.compile(r"(\d+):([0-5]\d)")
# `convertidos/lanzados`: dos numeros separados por una barra; \s* acepta espacios alrededor de ella.
FORMATO_TIROS = re.compile(r"(\d+)\s*/\s*(\d+)")


def es_inicio_titulo(texto: str) -> bool:
    """Si el texto empieza con `Estadísticas`, con o sin tilde: los Excel de la CABB dicen `Estadisticas`."""
    return normalizar_texto(texto).startswith(normalizar_texto(INICIO_TITULO))


class TituloPlanilla(NamedTuple):
    """Los 8 datos del titulo de la planilla, tal cual el archivo los nombra."""

    local: str
    visitante: str
    categoria: str
    ciudad: str
    competencia: str
    temporada: str
    organizador: str
    anio: str


def separar_titulo(titulo: str) -> TituloPlanilla:
    """
    Separa el titulo de la planilla en sus datos.

    Raises:
        FormatoArchivoInvalidoError: Si el titulo no tiene las 8 partes, no empieza con `Estadísticas`, le falta
            un dato o no nombra a dos clubes separados por ` vs `.
    """
    partes = partir_titulo(titulo)
    inicio = normalizar_texto(partes[0]) == normalizar_texto(INICIO_TITULO)
    if len(partes) == PARTES_TITULO and inicio and "" not in partes:
        clubes = partes[1].split(SEPARADOR_CLUBES)
        if len(clubes) == 2:
            return TituloPlanilla(*clubes, *partes[2:])
    raise FormatoArchivoInvalidoError(
        f"El título de la planilla no tiene el formato esperado ({FORMATO_TITULO}). Se leyó: '{limpiar(titulo)}'."
    )


def convertir_minutos(texto: str) -> float:
    """
    Convierte `mm:ss` en minutos con decimales, sin redondear: `16:30` -> 16.5.

    Raises:
        FormatoArchivoInvalidoError: Si el texto no tiene el formato `mm:ss`.
    """
    partes = FORMATO_MINUTOS.fullmatch(texto.strip())
    if partes is None:
        raise FormatoArchivoInvalidoError(f"Los minutos '{texto}' no tienen el formato mm:ss.")
    return int(partes[1]) + int(partes[2]) / 60


def convertir_tiros(texto: str) -> tuple[int, int]:
    """
    Convierte una celda `A/I` en (convertidos, lanzados): `1/8` -> (1, 8).

    Raises:
        FormatoArchivoInvalidoError: Si el texto no tiene el formato `convertidos/lanzados`.
    """
    partes = FORMATO_TIROS.fullmatch(texto.strip())
    if partes is None:
        raise FormatoArchivoInvalidoError(f"Los tiros '{texto}' no tienen el formato convertidos/lanzados.")
    return int(partes[1]), int(partes[2])


def convertir_entero(texto: str) -> int:
    """
    Convierte una celda con un numero entero: `12` -> 12.

    Raises:
        FormatoArchivoInvalidoError: Si el texto no son solo digitos.
    """
    if not texto.strip().isdecimal():
        raise FormatoArchivoInvalidoError(f"Se esperaba un número entero y se leyó '{texto}'.")
    return int(texto)


def armar_fila(celdas: Sequence[str]) -> FilaPlanillaDTO:
    """
    Arma la fila de un jugador, o la de `TOTALES`, con sus celdas en el orden de uno de los `FORMATOS_ENCABEZADOS`.

    Los `%`, `Num.`, `Tot.` y lo que sigue a las faltas (`VAL`, `+/-` o `V`) se ignoran.

    Raises:
        FormatoArchivoInvalidoError: Si faltan o sobran celdas, o si un valor no se puede convertir. El mensaje
            dice de quien es la fila.
    """
    largos = sorted({len(formato) for formato in FORMATOS_ENCABEZADOS})
    if len(celdas) not in largos:
        esperados = " o ".join(map(str, largos))
        raise FormatoArchivoInvalidoError(f"Una fila tiene {len(celdas)} columnas y se esperaban {esperados}.")
    _, nombre, minutos, pts, tiros2, _, tiros3, _, tiros1, _, def_, of, _, *resto = celdas[:COLUMNAS_LEIDAS]
    ast, rec, per, tap_c, tap_r, fal_c, fal_r = resto
    nombre = limpiar(nombre)
    try:
        t2c, t2l = convertir_tiros(tiros2)
        t3c, t3l = convertir_tiros(tiros3)
        t1c, t1l = convertir_tiros(tiros1)
        return FilaPlanillaDTO(
            nombre=nombre,
            minutos=convertir_minutos(minutos),
            puntos=convertir_entero(pts),
            t2c=t2c,
            t2l=t2l,
            t3c=t3c,
            t3l=t3l,
            t1c=t1c,
            t1l=t1l,
            rebotesDef=convertir_entero(def_),
            rebotesOf=convertir_entero(of),
            asistencias=convertir_entero(ast),
            recuperos=convertir_entero(rec),
            perdidas=convertir_entero(per),
            taponesRealizados=convertir_entero(tap_c),
            taponesRecibidos=convertir_entero(tap_r),
            faltasCometidas=convertir_entero(fal_c),
            faltasRecibidas=convertir_entero(fal_r),
        )
    except FormatoArchivoInvalidoError as e:
        raise FormatoArchivoInvalidoError(f"Fila de '{nombre}': {e}") from e


def armar_equipo(club: str, filas: Iterable[Sequence[str]]) -> EquipoPlanillaDTO:
    """
    Arma un equipo con las filas que siguen a sus encabezados. Deja de leer justo despues de la de `TOTALES`.

    Args:
        club (str): El nombre del club, tal cual esta en el archivo.
        filas (Iterable[Sequence[str]]): Las celdas de cada fila, en el orden de sus encabezados.

    Raises:
        FormatoArchivoInvalidoError: Si falta la fila `TOTALES` o si un valor no se puede convertir.
    """
    jugadores: list[FilaPlanillaDTO] = []
    for celdas in filas:
        datos = armar_fila(celdas)
        if datos.nombre == NOMBRE_TOTALES:
            return EquipoPlanillaDTO(club=club, jugadores=tuple(jugadores), totales=datos)
        jugadores.append(datos)
    raise FormatoArchivoInvalidoError(f"No se encontró la fila '{NOMBRE_TOTALES}' de '{club}'.")


def armar_planilla(titulo: str, equipos: Sequence[EquipoPlanillaDTO]) -> PlanillaPartidoDTO:
    """
    Junta el titulo con los dos equipos. El titulo dice cual es el local: no importa el orden de los bloques.

    Raises:
        FormatoArchivoInvalidoError: Si el titulo no tiene el formato o si los equipos no son los que nombra.
    """
    datos = separar_titulo(titulo)
    por_club = {equipo.club: equipo for equipo in equipos}
    # El largo descarta un club contra si mismo: los dos bloques quedarian en la misma clave
    if len(por_club) != 2 or set(por_club) != {datos.local, datos.visitante}:
        leidos = "' y '".join(equipo.club for equipo in equipos)
        raise FormatoArchivoInvalidoError(
            f"Los equipos de la planilla ('{leidos}') no son los del título ('{datos.local}' y '{datos.visitante}')."
        )
    return PlanillaPartidoDTO(
        local=por_club[datos.local],
        visitante=por_club[datos.visitante],
        categoria=datos.categoria,
        ciudad=datos.ciudad,
        competencia=datos.competencia,
        temporada=datos.temporada,
        organizador=datos.organizador,
        anio=datos.anio,
    )
