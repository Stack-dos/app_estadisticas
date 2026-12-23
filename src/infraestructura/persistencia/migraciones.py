"""Motor de migraciones de esquema SQLite sobre yoyo-migrations (US-204, ADR-004).

Aplica las migraciones pendientes al arrancar la app y reconoce bases existentes de
la v1.0.0 (que todavia no tienen tablas de control de yoyo) marcando la migracion
base ``0001_base_v1_0_0`` como aplicada sin ejecutarla ni tocar datos existentes.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from yoyo import get_backend, read_migrations  # type: ignore[import-untyped]
from yoyo.migrations import MigrationList  # type: ignore[import-untyped]

from config import rutas as r
from infraestructura.logger import get_logger
from infraestructura.persistencia.backup_service import PREFIJO_ANTES_DE_MIGRAR, borrar_copias_viejas, crear_copia

logger = get_logger(__name__)

ID_MIGRACION_BASE = "0001_base_v1_0_0"

# Conjunto exacto de tablas de negocio del esquema congelado en v1.0.0.
# Se usa para distinguir una base real de v1.0.0 de una base vacia o corrupta (ADR-004).
TABLAS_BASE_V1_0_0: frozenset[str] = frozenset(
    {
        "usuario",
        "club",
        "usuarioClub",
        "jugador",
        "jugadorClub",
        "competencia",
        "categoria",
        "competenciaCategoria",
        "inscripcion",
        "listaBuenaFe",
        "jugadorListaBuenaFe",
        "partido",
        "partidoCuarto",
        "jugadorPartido",
        "estadisticaEquipoPartido",
    }
)

_TABLAS_INTERNAS = frozenset({"sqlite_sequence", "yoyo_lock"})


class MigracionError(RuntimeError):
    """Error al verificar o aplicar migraciones de esquema sobre la base SQLite.

    Attributes:
        copia (Path | None): La copia de la base hecha antes de migrar (US-208), o None si no se llego a hacer.
            Si hay copia, la base pudo quedar a medias: cada migracion es una transaccion, y las anteriores a
            la que fallo ya quedaron aplicadas (F11).
    """

    def __init__(self, mensaje: str, copia: Path | None = None) -> None:
        super().__init__(mensaje)
        self.copia = copia


def _inspeccionar_tablas(ruta_db: Path) -> set[str]:
    """Devuelve los nombres de las tablas presentes en ``ruta_db`` (vacio si no existe)."""
    if not ruta_db.exists():
        return set()
    conexion = sqlite3.connect(ruta_db)
    try:
        filas = conexion.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        return {str(fila[0]) for fila in filas}
    finally:
        conexion.close()


def _leer_migraciones_aplicadas(ruta_db: Path) -> set[str]:
    """Devuelve los IDs registrados en ``_yoyo_migration`` sin escribir en la base.

    Se lee con ``sqlite3`` y no con yoyo: armar el backend ya escribe (crea ``yoyo_lock``
    si falta, y ``lock()`` inserta y borra una fila).
    """
    conexion = sqlite3.connect(ruta_db)
    try:
        filas = conexion.execute("SELECT migration_id FROM _yoyo_migration").fetchall()
        return {str(fila[0]) for fila in filas}
    finally:
        conexion.close()


def _verificar_que_no_es_mas_nueva(aplicadas: set[str], ids_conocidos: set[str]) -> None:
    """Frena si la base tiene migraciones aplicadas que esta version de la app no trae (US-208, AC3).

    Raises:
        MigracionError: si hay migraciones registradas en ``_yoyo_migration`` que no estan
            en la carpeta de migraciones de esta version.
    """
    desconocidas = sorted(aplicadas - ids_conocidos)
    if desconocidas:
        logger.error("La base fue migrada por una version mas nueva", extra={"migraciones": desconocidas})
        raise MigracionError(
            "La base de datos fue actualizada por una versión más nueva de la aplicación. "
            "Instalá la última versión para abrirla; no se modificó ningún dato. "
            f"(Migraciones desconocidas: {', '.join(desconocidas)})"
        )


def _copiar_antes_de_migrar(ruta_db: Path, carpeta: Path) -> Path:
    """Copia la base a ``carpeta`` y deja solo las ultimas copias de este tipo (US-208, AC1 y AC2).

    Raises:
        MigracionError: si no se pudo crear la copia; en ese caso no hay que migrar.
    """
    # Microsegundos al final: dos arranques en el mismo segundo no chocan y el nombre sigue ordenando por fecha
    destino = carpeta / f"{PREFIJO_ANTES_DE_MIGRAR}{datetime.now():%Y%m%d-%H%M%S-%f}.db"
    conexion = sqlite3.connect(ruta_db)
    try:
        copia = crear_copia(conexion, destino)
    except (sqlite3.Error, OSError) as exc:
        logger.exception("No se pudo copiar la base antes de migrar", extra={"destino": str(destino)})
        raise MigracionError(
            "No se pudo hacer la copia de seguridad de la base antes de actualizarla, así que no se "
            f"actualizó ni se modificó nada. Revisá que haya espacio y permisos en {carpeta}. ({exc})"
        ) from exc
    finally:
        conexion.close()
    borrar_copias_viejas(carpeta)
    return copia


def _detectar_baseline_v1_0_0(tablas: set[str]) -> bool:
    """Determina si la base corresponde a una instalacion v1.0.0 sin historial de yoyo.

    Returns:
        ``True`` si contiene todas las tablas de v1.0.0 y todavia no tiene
        ``_yoyo_migration``. ``False`` si la base esta vacia o ya esta gestionada
        por yoyo.

    Raises:
        MigracionError: si la base tiene tablas pero no tiene ``_yoyo_migration`` ni
            el conjunto completo de tablas de v1.0.0.
    """
    if "_yoyo_migration" in tablas:
        return False

    tablas_usuario = tablas - _TABLAS_INTERNAS
    if not tablas_usuario:
        return False

    if TABLAS_BASE_V1_0_0.issubset(tablas_usuario):
        return True

    faltantes = sorted(TABLAS_BASE_V1_0_0 - tablas_usuario)
    raise MigracionError(
        "La base de datos tiene un esquema incompleto o no reconocido "
        f"(sin historial de migraciones y faltan tablas de v1.0.0: {', '.join(faltantes)})."
    )


def _marcar_migracion_base(backend: Any, migraciones: Any) -> None:
    """Marca la migracion base v1.0.0 como aplicada en yoyo sin ejecutar su SQL."""
    base = [m for m in migraciones if m.id == ID_MIGRACION_BASE]
    if not base:
        raise MigracionError(f"No se encontro la migracion base esperada: '{ID_MIGRACION_BASE}'.")
    backend.mark_migrations(MigrationList(base))
    logger.info(
        "Base v1.0.0 detectada sin historial de yoyo; migracion base marcada como aplicada",
        extra={"migracion": ID_MIGRACION_BASE},
    )


def aplicar_migraciones(
    ruta_db: str | Path,
    migrations_dir: str | Path = r.MIGRATIONS_DIR,
    backups_dir: str | Path | None = None,
) -> list[str]:
    """Aplica todas las migraciones pendientes sobre la base SQLite en ``ruta_db``.

    Si la base ya tenia datos y hay pendientes, antes de escribir nada la copia a
    ``backups_dir`` (US-208).

    Args:
        ruta_db: Ruta al archivo ``.db`` de SQLite (si no existe, se crea).
        migrations_dir: Carpeta con los archivos ``.sql`` numerados de migracion.
        backups_dir: Carpeta de las copias; ``None`` usa ``rutas.BACKUPS_DIR``, leida al
            llamar y no al importar, asi los tests la pueden redirigir.

    Returns:
        Lista ordenada con los IDs de las migraciones aplicadas en esta ejecucion
        (lista vacia si la base ya estaba al dia).

    Raises:
        MigracionError: si la carpeta de migraciones no existe, si el esquema previo
            no es reconocible, si la base fue migrada por una version mas nueva (no se
            toca el archivo), si no se pudo copiar la base (no se migra) o si falla
            alguna migracion (se revierte solo esa; las anteriores quedan aplicadas).
            Si ya se habia copiado la base, la ruta viaja en ``MigracionError.copia``.
    """
    ruta = Path(ruta_db)
    carpeta = Path(migrations_dir)
    if not carpeta.is_dir():
        raise MigracionError(f"No existe la carpeta de migraciones: {carpeta}")

    copia: Path | None = None
    try:
        tablas_previas = _inspeccionar_tablas(ruta)
        es_baseline_v1 = _detectar_baseline_v1_0_0(tablas_previas)

        migraciones = read_migrations(str(carpeta))
        ids_conocidos = {str(m.id) for m in migraciones}
        # Todo esto solo lee: tiene que pasar antes de get_backend, que ya escribe en la base
        if "_yoyo_migration" in tablas_previas:
            aplicadas = _leer_migraciones_aplicadas(ruta)
            _verificar_que_no_es_mas_nueva(aplicadas, ids_conocidos)
        else:
            aplicadas = {ID_MIGRACION_BASE} if es_baseline_v1 else set()
        # Base vacia (instalacion nueva): no hay datos que proteger
        if aplicadas and ids_conocidos - aplicadas:
            copia = _copiar_antes_de_migrar(ruta, Path(backups_dir or r.BACKUPS_DIR))

        url_sqlite = f"sqlite:///{ruta.resolve().as_posix()}"
        backend = get_backend(url_sqlite)
        try:
            with backend.lock():
                if es_baseline_v1:
                    _marcar_migracion_base(backend, migraciones)

                pendientes = backend.to_apply(migraciones)
                if not pendientes:
                    logger.info("Base de datos al dia: no hay migraciones pendientes")
                    return []

                ids_pendientes = [str(m.id) for m in pendientes]
                logger.info("Aplicando migraciones pendientes", extra={"migraciones": ids_pendientes})
                backend.apply_migrations(pendientes)
                logger.info("Migraciones aplicadas correctamente", extra={"migraciones": ids_pendientes})
                return ids_pendientes
        finally:
            backend.connection.close()
    except MigracionError as err:
        err.copia = err.copia or copia
        raise
    except Exception as exc:
        logger.exception("Error al aplicar migraciones de esquema")
        raise MigracionError(f"No se pudo migrar la base de datos: {exc}", copia=copia) from exc


def aplicar_migraciones_en_memoria(
    conexion: sqlite3.Connection,
    migrations_dir: str | Path = r.MIGRATIONS_DIR,
) -> list[str]:
    """Aplica las migraciones en orden sobre una conexion SQLite ``:memory:`` (uso en tests).

    Args:
        conexion: Conexion abierta a una base en memoria.
        migrations_dir: Carpeta con los archivos ``.sql`` de migracion.

    Returns:
        Lista ordenada con los IDs de las migraciones aplicadas.

    Raises:
        MigracionError: si la carpeta no existe o falla alguna migracion.
    """
    carpeta = Path(migrations_dir)
    if not carpeta.is_dir():
        raise MigracionError(f"No existe la carpeta de migraciones: {carpeta}")

    try:
        migraciones = read_migrations(str(carpeta))
        aplicadas: list[str] = []
        for migracion in migraciones:
            sql = Path(migracion.path).read_text(encoding="utf-8")
            with conexion:
                conexion.executescript(sql)
            aplicadas.append(str(migracion.id))
        return aplicadas
    except Exception as exc:
        logger.exception("Error al aplicar migraciones en memoria")
        raise MigracionError(f"No se pudo inicializar el esquema en memoria: {exc}") from exc
