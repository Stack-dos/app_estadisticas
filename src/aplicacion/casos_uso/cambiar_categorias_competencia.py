from aplicacion.casos_uso.habilitar_categoria_competencia import HabilitarCategoriaEnCompetenciaUseCase
from aplicacion.casos_uso.listar_categorias_competencia import ListarCategoriasDeCompetenciaUseCase
from aplicacion.casos_uso.quitar_categoria_competencia import QuitarCategoriaDeCompetenciaUseCase
from aplicacion.dtos.categoria_dto import CategoriaDTO
from aplicacion.dtos.competencia_dto import CategoriaCompetenciaDTO
from aplicacion.servicios.unidad_de_trabajo import UnidadDeTrabajo
from dominio.repositorios.persistencia_error import PersistenciaError


class CambiarCategoriasDeCompetenciaUseCase:
    """Deja en una competencia las categorias pedidas (US-239). Se guardan todos los cambios o ninguno."""

    def __init__(
        self,
        habilitar_uc: HabilitarCategoriaEnCompetenciaUseCase,
        quitar_uc: QuitarCategoriaDeCompetenciaUseCase,
        listar_uc: ListarCategoriasDeCompetenciaUseCase,
        unidad_de_trabajo: UnidadDeTrabajo,
    ):
        """
        Args:
            habilitar_uc (HabilitarCategoriaEnCompetenciaUseCase): Habilita las que faltan.
            quitar_uc (QuitarCategoriaDeCompetenciaUseCase): Quita las que sobran.
            listar_uc (ListarCategoriasDeCompetenciaUseCase): Lee las habilitadas.
            unidad_de_trabajo (UnidadDeTrabajo): La transaccion que abarca a todos.
        """
        self._habilitar_uc = habilitar_uc
        self._quitar_uc = quitar_uc
        self._listar_uc = listar_uc
        self._unidad_de_trabajo = unidad_de_trabajo

    def ejecutar(self, idCompetencia: int, idCategorias: list[int]) -> list[CategoriaDTO]:
        """
        Args:
            idCompetencia (int): La competencia a cambiar.
            idCategorias (list[int]): Todas las categorias que tienen que quedar habilitadas.

        Raises:
            CompetenciaNoEncontradaError: Si la competencia no existe.
            CategoriaNoEncontradaError: Si una categoria pedida no existe.
            CategoriaConInscripcionesError: Si se quiere quitar una con clubes inscriptos.
            PersistenciaError: Si la base no pudo guardar.

        Returns:
            list[CategoriaDTO]: Las categorias que quedaron habilitadas.
        """
        with self._unidad_de_trabajo.transaccion():
            habilitadas = {c.idCategoria for c in self._listar_uc.ejecutar(idCompetencia)}
            pedidas = set(idCategorias)

            for idCategoria in pedidas - habilitadas:
                dto = CategoriaCompetenciaDTO(idCompetencia, idCategoria)
                if self._habilitar_uc.ejecutar(dto) is None:
                    # Solo una excepcion deshace la transaccion: devolver None dejaria los cambios a medias.
                    raise PersistenciaError("No se pudo habilitar la categoria")

            for idCategoria in habilitadas - pedidas:
                if self._quitar_uc.ejecutar(CategoriaCompetenciaDTO(idCompetencia, idCategoria)) is None:
                    raise PersistenciaError("No se pudo quitar la categoria")

            return self._listar_uc.ejecutar(idCompetencia)
