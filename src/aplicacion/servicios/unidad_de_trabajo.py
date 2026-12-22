from abc import ABC, abstractmethod
from contextlib import AbstractContextManager


class UnidadDeTrabajo(ABC):
    """Puerto: agrupa las escrituras de un caso de uso en una sola transaccion (F08).

    Uso, en todo caso de uso que escribe:

        with self._unidad_de_trabajo.transaccion():
            ...  # llamadas a los repositorios

    Si el bloque termina bien se confirma todo junto; si lanza una excepcion no queda nada guardado.
    Los repositorios no confirman por su cuenta: sin este bloque, lo que escriben no se guarda.

    Se puede anidar (un caso de uso que usa a otro): solo confirma o deshace la transaccion de afuera.
    Por eso, dentro de una transaccion no hay que atrapar el error de un caso de uso anidado y seguir:
    lo que llego a escribir antes de fallar se confirmaria con el resto.

    Vive en la capa de aplicacion porque la usan los casos de uso; la implementacion SQLite esta en
    `infraestructura/persistencia/unidad_de_trabajo.py`.
    """

    @abstractmethod
    def transaccion(self) -> AbstractContextManager[None]:
        """Devuelve un context manager: la transaccion dura lo que dura el bloque `with`."""
