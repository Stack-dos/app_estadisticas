"""CambiarCategoriasDeCompetenciaUseCase (US-239). El todo o nada se prueba con SQLite en test_api_torneos."""

from unittest.mock import MagicMock

import pytest
from dobles_prueba import UnidadDeTrabajoFalsa

from aplicacion.casos_uso.cambiar_categorias_competencia import CambiarCategoriasDeCompetenciaUseCase
from aplicacion.casos_uso.habilitar_categoria_competencia import HabilitarCategoriaEnCompetenciaUseCase
from aplicacion.casos_uso.listar_categorias_competencia import ListarCategoriasDeCompetenciaUseCase
from aplicacion.casos_uso.quitar_categoria_competencia import QuitarCategoriaDeCompetenciaUseCase
from aplicacion.dtos.categoria_dto import CategoriaDTO
from aplicacion.dtos.competencia_dto import CategoriaCompetenciaDTO
from dominio.exceptions import CompetenciaNoEncontradaError
from dominio.repositorios.persistencia_error import PersistenciaError

U13, U15 = CategoriaDTO(1, "U13"), CategoriaDTO(2, "U15")


@pytest.fixture
def dobles():
    habilitar = MagicMock(spec=HabilitarCategoriaEnCompetenciaUseCase)
    quitar = MagicMock(spec=QuitarCategoriaDeCompetenciaUseCase)
    listar = MagicMock(spec=ListarCategoriasDeCompetenciaUseCase)
    listar.ejecutar.return_value = [U13]
    uc = CambiarCategoriasDeCompetenciaUseCase(habilitar, quitar, listar, UnidadDeTrabajoFalsa())
    return uc, habilitar, quitar, listar


def test_habilita_las_que_faltan_quita_las_que_sobran_y_devuelve_las_que_quedaron(dobles):
    uc, habilitar, quitar, listar = dobles
    listar.ejecutar.side_effect = [[U13], [U15]]

    assert uc.ejecutar(3, [2, 2]) == [U15]
    habilitar.ejecutar.assert_called_once_with(CategoriaCompetenciaDTO(3, 2))
    quitar.ejecutar.assert_called_once_with(CategoriaCompetenciaDTO(3, 1))


def test_sin_cambios_no_escribe(dobles):
    uc, habilitar, quitar, _ = dobles

    assert uc.ejecutar(3, [1]) == [U13]
    habilitar.ejecutar.assert_not_called()
    quitar.ejecutar.assert_not_called()


def test_competencia_inexistente_aunque_no_haya_cambios(dobles):
    uc, _, _, listar = dobles
    listar.ejecutar.side_effect = CompetenciaNoEncontradaError("no existe")

    with pytest.raises(CompetenciaNoEncontradaError):
        uc.ejecutar(99, [])


@pytest.mark.parametrize("cual, pedidas", [("habilitar", [1, 2]), ("quitar", [])])
def test_si_no_se_pudo_guardar_lanza_persistencia_error(dobles, cual, pedidas):
    uc, habilitar, quitar, _ = dobles
    {"habilitar": habilitar, "quitar": quitar}[cual].ejecutar.return_value = None

    with pytest.raises(PersistenciaError):
        uc.ejecutar(3, pedidas)
