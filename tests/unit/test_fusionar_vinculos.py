"""Como se unen los vinculos de dos jugadores que son la misma persona (US-234)."""

import pytest

from dominio.entidades.jugador import JugadorClub, fusionar_vinculos

ATENAS, PESCA = 1, 2


def _vinculos(*filas: tuple[int, str, str | None]) -> list[JugadorClub]:
    return [JugadorClub(fechaDesde=desde, fechaHasta=hasta, idClub=club) for club, desde, hasta in filas]


@pytest.mark.parametrize(
    ("queda", "absorbido", "esperado"),
    [
        pytest.param([], [(ATENAS, "2024", None)], [(ATENAS, "2024", None)], id="sin-club-toma-el-del-absorbido"),
        pytest.param(
            [(ATENAS, "2024", None)], [(ATENAS, "2022", None)], [(ATENAS, "2022", None)], id="mismo-club-fecha-vieja"
        ),
        pytest.param(
            [(ATENAS, "2022", None)], [(ATENAS, "2024", None)], [(ATENAS, "2022", None)], id="mismo-club-al-reves"
        ),
        pytest.param(
            [(ATENAS, "2024", None)],
            [(PESCA, "2022", None)],
            [(ATENAS, "2024", None), (PESCA, "2022", "2024")],
            id="otro-club-se-cierra-al-empezar-el-vigente",
        ),
        pytest.param(
            [(ATENAS, "2022", None)],
            [(PESCA, "2024", None)],
            [(ATENAS, "2022", None), (PESCA, "2024", "2024")],
            id="otro-club-mas-nuevo-no-cierra-antes-de-empezar",
        ),
        pytest.param(
            [(ATENAS, "2022", "2023")],
            [(ATENAS, "2022", "2024")],
            [(ATENAS, "2022", "2024")],
            id="cerrados-repetidos-queda-el-mas-largo",
        ),
        pytest.param(
            [(ATENAS, "2022", None)],
            [(ATENAS, "2022", "2023"), (PESCA, "2020", "2021")],
            [(ATENAS, "2022", None), (PESCA, "2020", "2021")],
            id="el-vigente-gana-al-cerrado-repetido",
        ),
        pytest.param(
            [(ATENAS, "2022", "2023"), (ATENAS, "2024", None)],
            [(ATENAS, "2022", None)],
            [(ATENAS, "2022", None)],
            id="el-vigente-unido-cae-sobre-uno-cerrado",
        ),
    ],
)
def test_fusionar_vinculos(queda, absorbido, esperado):
    resultado = fusionar_vinculos(_vinculos(*queda), _vinculos(*absorbido))

    assert sorted((v.idClub, v.fechaDesde, v.fechaHasta or "") for v in resultado) == sorted(
        (club, desde, hasta or "") for club, desde, hasta in esperado
    )
