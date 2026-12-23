"""Dobles de prueba compartidos por los tests unitarios y de integracion."""

from collections.abc import Iterator
from contextlib import contextmanager

from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo


class UnidadDeTrabajoFalsa(UnidadDeTrabajo):
    """Unidad de trabajo sin base de datos (F08): cuenta cuantas transacciones se confirmaron y se deshicieron.

    Sirve en los tests unitarios, donde los repositorios son `Mock`. En los de integracion se usa la real
    (`SqliteUnidadDeTrabajo`) sobre la misma conexion que los repositorios.
    """

    def __init__(self) -> None:
        self.confirmadas = 0
        self.deshechas = 0

    @contextmanager
    def transaccion(self) -> Iterator[None]:
        try:
            yield
        except BaseException:
            self.deshechas += 1
            raise
        self.confirmadas += 1
