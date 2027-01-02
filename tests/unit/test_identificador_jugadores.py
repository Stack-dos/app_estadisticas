"""Tests de IdentificadorJugadores (US-211), con el repositorio falso de MagicMock(spec=...)."""

from unittest.mock import MagicMock

import pytest

from aplicacion.servicios.identificador_jugadores import (
    Ambiguo,
    Existente,
    IdentificadorJugadores,
    Nuevo,
    clave_nombre,
    se_parecen,
)
from dominio.entidades.jugador import Jugador
from dominio.exceptions import DatoInvalidoError
from dominio.repositorios.jugador_repositorio import JugadorRepositorio

PEREZ = Jugador(nombre="Juan Cruz", apellido="Pérez", idJugador=1)
OTRO_PEREZ = Jugador(nombre="JUAN CRUZ", apellido="PEREZ", idJugador=2)
GOMEZ = Jugador(nombre="Ana", apellido="Gómez", idJugador=3)
GOMEZ_DEL_CLUB_2 = Jugador(nombre="Ana", apellido="Gómez", idJugador=4)


def _identificador(**jugadores_por_club: list[Jugador]) -> IdentificadorJugadores:
    """`_identificador(club1=[...], club2=[...])`: lo que devuelve el repositorio para cada club."""
    repo = MagicMock(spec=JugadorRepositorio)
    repo.listar_conocidos_del_club.side_effect = lambda id_club: jugadores_por_club.get(f"club{id_club}", [])
    return IdentificadorJugadores(repo)


def test_sin_coincidencias_es_nuevo_con_el_nombre_separado():
    resultado = _identificador(club1=[GOMEZ]).identificar(["DE LA FUENTE, JUAN CRUZ"], id_club=1)

    assert resultado == [Nuevo(nombre="JUAN CRUZ", apellido="DE LA FUENTE")]


def test_una_coincidencia_es_existente_aunque_cambien_tildes_mayusculas_y_espacios():
    resultado = _identificador(club1=[PEREZ, GOMEZ]).identificar(["  PEREZ ,  JUAN   CRUZ "], id_club=1)

    assert resultado == [Existente(PEREZ)]


def test_dos_coincidencias_es_ambiguo_con_los_candidatos():
    resultado = _identificador(club1=[PEREZ, OTRO_PEREZ]).identificar(["PÉREZ, JUAN CRUZ"], id_club=1)

    assert resultado == [Ambiguo(nombre="JUAN CRUZ", apellido="PÉREZ", candidatos=(PEREZ, OTRO_PEREZ))]


def test_el_mismo_nombre_en_otro_club_es_nuevo():
    identificador = _identificador(club1=[GOMEZ], club2=[GOMEZ_DEL_CLUB_2])

    assert identificador.identificar(["GÓMEZ, ANA"], id_club=2) == [Existente(GOMEZ_DEL_CLUB_2)]
    assert identificador.identificar(["GÓMEZ, ANA"], id_club=3) == [Nuevo(nombre="ANA", apellido="GÓMEZ")]


def test_identifica_un_listado_entero_en_orden_y_consulta_el_repositorio_una_vez():
    repo = MagicMock(spec=JugadorRepositorio)
    repo.listar_conocidos_del_club.return_value = [PEREZ, GOMEZ]

    resultado = IdentificadorJugadores(repo).identificar(["GOMEZ, ANA", "SOSA, EVA", "PEREZ, JUAN CRUZ"], id_club=1)

    assert resultado == [Existente(GOMEZ), Nuevo(nombre="EVA", apellido="SOSA"), Existente(PEREZ)]
    repo.listar_conocidos_del_club.assert_called_once_with(1)


def test_no_confunde_nombre_con_apellido():
    juan_cruz = Jugador(nombre="Cruz", apellido="Juan", idJugador=5)

    assert _identificador(club1=[juan_cruz]).identificar(["CRUZ, JUAN"], id_club=1) == [
        Nuevo(nombre="JUAN", apellido="CRUZ")
    ]


@pytest.mark.parametrize("nombre_completo", ["PEREZ JUAN", "PEREZ,", ", JUAN", " , ", ""])
def test_un_nombre_sin_el_formato_de_la_cab_lanza_error(nombre_completo):
    with pytest.raises(DatoInvalidoError, match="APELLIDOS, NOMBRES"):
        _identificador().identificar([nombre_completo], id_club=1)


# ----------------------------------------------------------------------------- clave_nombre (F05)


@pytest.mark.parametrize(
    ("nombre", "apellido"),
    [
        ("JUAN  CRUZ", "PEREZ"),  # doble espacio
        ("  Juan Cruz ", "Pérez"),  # bordes, mayusculas y tildes
        ("JUAN CRUZ", "PEREZ"),
    ],
)
def test_clave_nombre_ignora_espacios_de_mas_tildes_y_mayusculas(nombre, apellido):
    assert clave_nombre(nombre, apellido) == clave_nombre("Juan Cruz", "Perez")


def test_clave_nombre_trata_el_guion_blando_como_un_guion():
    assert clave_nombre("ANA", "GARCIA\xadLOPEZ") == clave_nombre("ANA", "GARCIA-LOPEZ")


def test_clave_nombre_no_confunde_un_apellido_compuesto_con_uno_pegado():
    assert clave_nombre("ANA", "GARCIA-LOPEZ") != clave_nombre("ANA", "GARCIALOPEZ")


def test_un_jugador_guardado_con_guion_blando_se_reconoce_desde_el_excel():
    repo = MagicMock(spec=JugadorRepositorio)
    guardado = Jugador(idJugador=3, nombre="ANA", apellido="GARCIA\xadLOPEZ")
    repo.listar_conocidos_del_club.return_value = [guardado]

    resultado = IdentificadorJugadores(repo).identificar(["GARCIA-LOPEZ, ANA"], id_club=1)

    assert resultado == [Existente(guardado)]


@pytest.mark.parametrize(
    ("uno", "otro", "esperado"),
    [
        (("Simon", "Timbo"), ("SIMON LUIS", "TIMBÓ"), True),  # falta el segundo nombre
        (("Rami", "Sauce"), ("RAMIRO", "SAUCE"), True),  # apodo: el comienzo del nombre
        (("Julia", "Molle"), ("ANA JULIA", "MOLLE"), True),  # usa el segundo nombre
        (("Ulises", "Lapacho"), ("ULISES JOSE", "LAPACHO CEIBO"), True),  # un solo apellido
        (("Ana", "Garcia"), ("ANA", "GARCIA\xadLOPEZ"), True),  # apellido con guion
        (("Dante", "Algarobo"), ("DANTE LUIS", "ALGARROBO"), True),  # error de tipeo en el apellido
        (("Lautro", "Tala"), ("JOSE LAUTARO", "TALA CEIBO"), True),  # y en el nombre
        (("Gael", "Tala"), ("ANA JULIA", "TALA"), False),  # mismo apellido, otra persona
        (("Juan", "Perez"), ("JUAN", "GOMEZ"), False),
        (("Ana", "De La Fuente"), ("ANA", "DE LA CRUZ"), False),  # comparten "de la", no el apellido
        (("Luis", "Sosa"), ("LUZ", "SOSA"), False),  # las cortas no toleran errores
        (("Jo", "Sosa"), ("JOAQUIN", "SOSA"), False),  # dos letras no alcanzan
        (("Ana", "-"), ("ANA", "SOSA"), False),  # sin apellido no se sabe
    ],
)
def test_se_parecen_sugiere_nombres_cortos_y_errores_de_tipeo(uno, otro, esperado):
    a, b = Jugador(*uno), Jugador(*otro)
    assert (se_parecen(a, b), se_parecen(b, a)) == (esperado, esperado)
