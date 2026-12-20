class PersistenciaError(Exception):
    """La base de datos no pudo completar una escritura: bloqueada, disco lleno o una restriccion violada (F09).

    No hereda de `ErrorDeDominio`: no es un dato mal cargado sino una falla de la base. Los repositorios la
    lanzan con `raise ... from e`, asi el error original de SQLite queda en `__cause__` y sale en el log.
    """
