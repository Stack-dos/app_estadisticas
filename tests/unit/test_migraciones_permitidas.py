"""US-209, AC1: las migraciones solo pueden agregar, nunca borrar ni cambiar datos.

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
# shortcut: todo UPDATE esta prohibido; la US-231 suma la excepcion del backfill de sync_id.
_PROHIBIDA = re.compile(
    r"(?:^|;)\s*("
    r"DROP\s+TABLE"
    r"|DELETE\b"
    r"|UPDATE\b"
    rf"|ALTER\s+TABLE\s+{_IDENTIFICADOR}\s+(?:DROP|RENAME)\b"
    r")",
    re.IGNORECASE,
)


def sentencias_prohibidas(sql: str) -> list[tuple[int, str]]:
    """Devuelve (linea, sentencia) por cada sentencia destructiva de ``sql``."""
    limpio = _COMENTARIO_O_STRING.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), sql)
    return [(limpio.count("\n", 0, m.start(1)) + 1, " ".join(m.group(1).split())) for m in _PROHIBIDA.finditer(limpio)]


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
    ],
)
def test_permite_sentencias_aditivas(sql: str):
    assert sentencias_prohibidas(sql) == []


def test_informa_la_linea_de_la_sentencia():
    sql = "-- US-XXX\nCREATE TABLE a (id integer);\n\nALTER TABLE a\n  RENAME TO b;\n"
    assert sentencias_prohibidas(sql) == [(4, "ALTER TABLE a RENAME")]
