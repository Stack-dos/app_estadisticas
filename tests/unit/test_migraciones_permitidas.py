"""US-209, AC1: las migraciones solo pueden agregar, nunca borrar ni cambiar datos.

Unica excepcion estructural: reconstruir una tabla completa para cambiar un CHECK (ADR-013).

Recorre la carpeta de migraciones y falla si alguna tiene una sentencia destructiva,
diciendo archivo y linea. La otra mitad de la guardia (no editar migraciones que ya
estan en la rama base) es un paso del CI: job "guardia-migraciones" de MainAction.yml.
"""

import re
from pathlib import Path

import pytest

import config.rutas as r

# Comentarios y strings se vacian antes de buscar: un "-- DROP TABLE" o un INSERT con el
# texto 'DELETE' no son sentencias. Se reemplazan por espacios para no correr las lineas.
_COMENTARIO_O_STRING = re.compile(r"--[^\n]*|/\*.*?\*/|'(?:[^']|'')*'", re.DOTALL)

_IDENTIFICADOR = r'(?:"[^"]*"|`[^`]*`|\[[^\]]*\]|\S+)'

# Solo al inicio de una sentencia (despues de ";" o del principio del archivo): asi el
# "ON DELETE CASCADE" de una FOREIGN KEY no cuenta.
# Todo UPDATE esta prohibido, salvo la unica excepcion de US-231: el backfill tecnico de
# sync_id (y opcionalmente updated_at) sobre filas viejas (WHERE sync_id IS NULL).
_PROHIBIDA = re.compile(
    r"(?:^|;)\s*("
    r"DROP\s+TABLE"
    r"|DELETE\b"
    r"|UPDATE\b"
    rf"|ALTER\s+TABLE\s+{_IDENTIFICADOR}\s+(?:DROP|RENAME)\b"
    r")",
    re.IGNORECASE,
)

_COLUMNAS_BACKFILL_SYNC = frozenset({"sync_id", "updated_at"})
_BACKFILL_SYNC_UPDATE = re.compile(
    rf"^UPDATE\s+{_IDENTIFICADOR}\s+SET\s+(.+?)\s+WHERE\s+sync_id\s+IS\s+NULL\s*$",
    re.IGNORECASE | re.DOTALL,
)
_ASIGNACION_COLUMNA = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", re.DOTALL)


def _separar_asignaciones_set(clausula_set: str) -> list[str]:
    """Separa asignaciones ``col = expr`` por comas fuera de parentesis."""
    partes: list[str] = []
    inicio = 0
    profundidad = 0
    for idx, ch in enumerate(clausula_set):
        if ch == "(":
            profundidad += 1
        elif ch == ")":
            profundidad -= 1
            if profundidad < 0:
                return []
        elif ch == "," and profundidad == 0:
            partes.append(clausula_set[inicio:idx])
            inicio = idx + 1
    if profundidad != 0:
        return []
    partes.append(clausula_set[inicio:])
    return partes


def _es_backfill_sync_permitido(sentencia: str) -> bool:
    """Devuelve True solo si ``sentencia`` es un backfill de ``sync_id`` (US-231) sin columnas de negocio."""
    match = _BACKFILL_SYNC_UPDATE.match(sentencia.strip())
    if not match:
        return False
    asignaciones = _separar_asignaciones_set(match.group(1))
    if not asignaciones:
        return False
    columnas: set[str] = set()
    for asignacion in asignaciones:
        col_match = _ASIGNACION_COLUMNA.match(asignacion)
        if not col_match:
            return False
        columna = col_match.group(1).lower()
        if columna not in _COLUMNAS_BACKFILL_SYNC:
            return False
        columnas.add(columna)
    return "sync_id" in columnas


def _tablas_reconstruidas(sql: str) -> set[str]:
    """Tablas que ``sql`` reconstruye completas (ADR-013), unico caso en que se permite DROP TABLE y RENAME.

    Una reconstruccion de ``X`` tiene las tres piezas: ``CREATE TABLE X_nueva``, ``INSERT INTO X_nueva ...
    SELECT ... FROM X`` (copia los datos) y ``ALTER TABLE X_nueva RENAME TO X``. Sin la copia, borrar
    la tabla perderia datos, asi que falta una pieza y sigue prohibido.
    """
    renombradas = re.findall(r"ALTER\s+TABLE\s+(\w+)_nueva\s+RENAME\s+TO\s+(\w+)\s*;", sql, re.IGNORECASE)
    return {
        tabla
        for origen, tabla in renombradas
        if origen == tabla
        and re.search(rf"CREATE\s+TABLE\s+{tabla}_nueva\b", sql, re.IGNORECASE)
        and re.search(rf"INSERT\s+INTO\s+{tabla}_nueva\b[^;]*\bSELECT\b[^;]*\bFROM\s+{tabla}\b", sql, re.IGNORECASE)
    }


def _es_parte_de_reconstruccion(sentencia: str, reconstruidas: set[str]) -> bool:
    """True si ``sentencia`` es el DROP TABLE X o el RENAME de X_nueva de una reconstruccion completa."""
    match = re.fullmatch(
        r"DROP\s+TABLE\s+(\w+)\s*|ALTER\s+TABLE\s+(\w+)_nueva\s+RENAME\s+TO\s+(\w+)\s*", sentencia, re.IGNORECASE
    )
    if match is None:
        return False
    if match.group(1):
        return match.group(1) in reconstruidas
    return match.group(2) == match.group(3) and match.group(2) in reconstruidas


def sentencias_prohibidas(sql: str) -> list[tuple[int, str]]:
    """Devuelve (linea, sentencia) por cada sentencia destructiva de ``sql``."""
    limpio = _COMENTARIO_O_STRING.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), sql)
    reconstruidas = _tablas_reconstruidas(limpio)
    violaciones: list[tuple[int, str]] = []
    for match in _PROHIBIDA.finditer(limpio):
        sentencia_keyword = " ".join(match.group(1).split())
        fin_sentencia = limpio.find(";", match.start(1))
        sentencia_completa = limpio[match.start(1) : fin_sentencia if fin_sentencia != -1 else len(limpio)]
        if _es_parte_de_reconstruccion(sentencia_completa, reconstruidas):
            continue
        if sentencia_keyword.upper() == "UPDATE" and _es_backfill_sync_permitido(sentencia_completa):
            continue
        linea = limpio.count("\n", 0, match.start(1)) + 1
        violaciones.append((linea, sentencia_keyword))
    return violaciones


MIGRACIONES = sorted(Path(r.MIGRATIONS_DIR).glob("*.sql"))


def test_hay_migraciones_para_revisar():
    # Si la carpeta se mueve y el glob queda vacio, el test de abajo pasaria sin revisar nada.
    assert MIGRACIONES


@pytest.mark.parametrize("migracion", MIGRACIONES, ids=lambda p: p.name)
def test_las_migraciones_solo_agregan(migracion: Path):
    violaciones = sentencias_prohibidas(migracion.read_text(encoding="utf-8"))
    assert not violaciones, "\n".join(
        f"{migracion.name}:{linea}: {sentencia} esta prohibido (ver docs/info_modulo/12-como-agregar-una-migracion.md)"
        for linea, sentencia in violaciones
    )


@pytest.mark.parametrize(
    "sql",
    [
        "DROP TABLE club;",
        "drop table if exists club;",
        "ALTER TABLE club DROP COLUMN nombre;",
        "ALTER TABLE club RENAME TO clubes;",
        "ALTER TABLE club RENAME COLUMN nombre TO nombreClub;",
        'ALTER TABLE "mi tabla" RENAME TO otra;',
        "DELETE FROM jugador;",
        "UPDATE jugador SET nombre = 'x';",
        "UPDATE jugador SET sync_id = 'uuid-1';",
        "UPDATE jugador SET sync_id = 'uuid-1', nombre = 'x' WHERE sync_id IS NULL;",
        "UPDATE jugador SET updated_at = '2026-01-01T00:00:00Z' WHERE sync_id IS NULL;",
        "UPDATE jugador SET sync_id = 'uuid-1' WHERE idJugador = 1;",
        "CREATE TABLE a (id integer);\n  DELETE FROM a;",
    ],
)
def test_detecta_sentencias_destructivas(sql: str):
    assert sentencias_prohibidas(sql)


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE IF NOT EXISTS ejemplo (id integer PRIMARY KEY) STRICT;",
        "CREATE INDEX IF NOT EXISTS ix_club_nombre ON club (nombre);",
        "ALTER TABLE club ADD COLUMN notas text NULL;",
        "INSERT INTO categoria (nombre) VALUES ('U13');",
        # FOREIGN KEY con acciones: DELETE/UPDATE no estan al inicio de una sentencia
        "CREATE TABLE a (idClub integer, FOREIGN KEY (idClub) REFERENCES club (idClub)"
        " ON DELETE CASCADE ON UPDATE CASCADE);",
        "-- antes se hacia DROP TABLE club;\nCREATE TABLE b (id integer);",
        "/* DELETE FROM club; */ CREATE TABLE c (id integer);",
        "INSERT INTO nota (texto) VALUES ('no; DROP TABLE club; ni '' DELETE');",
        # US-231: backfill tecnico permitido de sync_id (y opcionalmente updated_at)
        "UPDATE club SET sync_id = lower(hex(randomblob(4)) || '-' || substr(hex(randomblob(2)), 2)) "
        "WHERE sync_id IS NULL;",
        "UPDATE partido SET sync_id = lower(hex(randomblob(16))), "
        "updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now') WHERE sync_id IS NULL;",
    ],
)
def test_permite_sentencias_aditivas(sql: str):
    assert sentencias_prohibidas(sql) == []


_CREAR_NUEVA = "CREATE TABLE t_nueva (a integer);\n"
_COPIAR = "INSERT INTO t_nueva (a) SELECT a FROM t;\n"
_BORRAR_Y_RENOMBRAR = "DROP TABLE t;\nALTER TABLE t_nueva RENAME TO t;\n"


def test_permite_reconstruir_una_tabla_completa():
    """ADR-013: crear la nueva, copiar, borrar la vieja y renombrar es la unica forma de cambiar un CHECK."""
    assert sentencias_prohibidas(_CREAR_NUEVA + _COPIAR + _BORRAR_Y_RENOMBRAR) == []


@pytest.mark.parametrize(
    "sql",
    [
        pytest.param(_CREAR_NUEVA + _BORRAR_Y_RENOMBRAR, id="sin-copiar-los-datos"),
        pytest.param(_COPIAR + _BORRAR_Y_RENOMBRAR, id="sin-crear-la-nueva"),
        pytest.param(_CREAR_NUEVA + _COPIAR + "DROP TABLE t;\n", id="sin-renombrar"),
        pytest.param(_CREAR_NUEVA + "-- " + _COPIAR + _BORRAR_Y_RENOMBRAR, id="copia-comentada"),
        pytest.param(_CREAR_NUEVA + _COPIAR + _BORRAR_Y_RENOMBRAR + "DROP TABLE otra;", id="borra-otra-tabla"),
        pytest.param(
            _CREAR_NUEVA + _COPIAR + "DROP TABLE t;\nALTER TABLE t_nueva RENAME TO otra;", id="renombra-a-otro-nombre"
        ),
    ],
)
def test_reconstruccion_incompleta_sigue_prohibida(sql: str):
    assert sentencias_prohibidas(sql)


def test_informa_la_linea_de_la_sentencia():
    sql = "-- US-XXX\nCREATE TABLE a (id integer);\n\nALTER TABLE a\n  RENAME TO b;\n"
    assert sentencias_prohibidas(sql) == [(4, "ALTER TABLE a RENAME")]
