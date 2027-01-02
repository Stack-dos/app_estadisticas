"""Fusionar dos jugadores que son la misma persona, sobre la base real (US-234)."""

import pytest

from aplicacion.casos_uso.fusionar_jugadores import FusionarJugadoresUseCase
from aplicacion.casos_uso.listar_jugadores_duplicados import ListarJugadoresDuplicadosUseCase
from dominio.entidades.jugador import JugadorClub
from dominio.exceptions import DatoInvalidoError, JugadoresConPartidoEnComunError, JugadorNoEncontradoError
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.repositorios.sqlite_jugador_repositorio import SqliteJugadorRepositorio
from infraestructura.repositorios.sqlite_partido_repositorio import SqlitePartidoRepositorio

TABLAS = ("jugador", "jugadorPartido", "jugadorClub", "jugadorListaBuenaFe", "sync_outbox")


@pytest.fixture
def repo(db_conexion):
    return SqliteJugadorRepositorio(db_conexion)


@pytest.fixture
def fusionar(db_conexion, repo):
    return FusionarJugadoresUseCase(repo, SqliteUnidadDeTrabajo(db_conexion))


@pytest.fixture
def par(repo, crear_jugador) -> tuple[int, int]:
    """El que queda (sin año) y el absorbido, con el mismo nombre escrito distinto."""
    queda = repo.guardar(crear_jugador(nombre="Lucas", apellido="Pérez", anioNacimiento=None))
    absorbido = repo.guardar(crear_jugador(nombre="LUCAS", apellido="PEREZ", anioNacimiento=2010))
    return queda.idJugador, absorbido.idJugador


@pytest.fixture
def jugar(db_conexion, crear_partido, crear_boxscore):
    """Carga un partido con esos jugadores, o lo edita si se le pasa el id."""

    def _jugar(*jugadores: int, fecha: str = "2026-05-10", id_partido: int | None = None) -> int:
        filas = [crear_boxscore(idJugador=j, idPartido=id_partido or 0) for j in jugadores]
        partido = crear_partido(fecha=fecha, idPartido=id_partido)
        guardado, _ = SqlitePartidoRepositorio(db_conexion).save_with_boxscore(partido, filas)
        db_conexion.commit()
        return guardado.idPartido

    return _jugar


def _filas(conexion, sql: str, *valores) -> list[tuple]:
    return [tuple(f) for f in conexion.execute(sql, valores)]


def _foto(conexion) -> dict[str, list[tuple]]:
    return {t: _filas(conexion, f"SELECT * FROM {t} ORDER BY rowid") for t in TABLAS}  # noqa: S608


def test_pasa_partidos_vinculos_y_listas_y_deja_el_tombstone(db_conexion, repo, fusionar, par, jugar):
    queda, absorbido = par
    propio, movido = jugar(queda), jugar(absorbido, fecha="2026-05-17")
    repo.link_to_club(JugadorClub("2024-01-01", None, queda, 1))
    repo.link_to_club(JugadorClub("2022-01-01", None, absorbido, 2))
    listas = [f[0] for f in _filas(db_conexion, "SELECT idListaBuenaFe FROM listaBuenaFe LIMIT 2")]
    db_conexion.executemany(
        "INSERT INTO jugadorListaBuenaFe (idJugador, idListaBuenaFe) VALUES (?, ?)",
        [(queda, listas[0]), (absorbido, listas[0]), (absorbido, listas[1])],
    )
    [(sync_partido,)] = _filas(db_conexion, "SELECT sync_id FROM jugadorPartido WHERE idJugador = ?", absorbido)
    [(sync_jugador,)] = _filas(db_conexion, "SELECT sync_id FROM jugador WHERE idJugador = ?", absorbido)
    db_conexion.execute("DELETE FROM sync_outbox")
    db_conexion.commit()

    previa = fusionar.vista_previa(queda, absorbido)
    resultado = fusionar.ejecutar(queda, absorbido)

    assert (previa.partidos, previa.vinculos, previa.listas, previa.partidos_en_comun) == (1, 1, 1, [])
    assert previa.club_que_deja == _filas(db_conexion, "SELECT nombre FROM club WHERE idClub = 2")[0][0]
    assert (resultado.id, resultado.nombre_completo, resultado.anioNacimiento) == (queda, "Lucas Pérez", 2010)
    assert _filas(
        db_conexion, "SELECT idPartido FROM jugadorPartido WHERE idJugador = ? ORDER BY idPartido", queda
    ) == [(propio,), (movido,)]
    assert [(v.idClub, v.fechaDesde, v.fechaHasta) for v in repo.historial_vinculos(queda)] == [
        (2, "2022-01-01", "2024-01-01"),
        (1, "2024-01-01", None),
    ]
    assert _filas(
        db_conexion, "SELECT idListaBuenaFe FROM jugadorListaBuenaFe WHERE idJugador = ? ORDER BY 1", queda
    ) == [(lista,) for lista in sorted(listas)]
    for tabla in ("jugadorPartido", "jugadorClub", "jugadorListaBuenaFe"):
        assert _filas(db_conexion, f"SELECT 1 FROM {tabla} WHERE idJugador = ?", absorbido) == []  # noqa: S608
    assert repo.buscar_por_id(absorbido) is None
    assert _filas(db_conexion, "SELECT deleted_at IS NOT NULL FROM jugador WHERE idJugador = ?", absorbido) == [(1,)]
    outbox = _filas(db_conexion, "SELECT tabla, sync_id, operacion FROM sync_outbox ORDER BY id")
    assert outbox[:2] == [("jugadorPartido", sync_partido, "UPSERT"), ("jugador", sync_jugador, "DELETE")]
    assert [(t, o) for t, _, o in outbox[2:]] == [("jugador", "UPSERT")]  # el año que se completo


def test_si_jugaron_el_mismo_partido_no_fusiona_y_dice_cual(db_conexion, fusionar, par, jugar):
    jugar(*par)
    antes = _foto(db_conexion)

    [en_comun] = fusionar.vista_previa(*par).partidos_en_comun
    with pytest.raises(JugadoresConPartidoEnComunError) as error:
        fusionar.ejecutar(*par)

    assert en_comun.startswith("2026-05-10: ") and " vs " in en_comun
    assert en_comun in str(error.value)
    assert _foto(db_conexion) == antes


@pytest.mark.parametrize("sacado", ["queda", "absorbido"])
def test_una_fila_borrada_no_es_conflicto_ni_choca_con_la_clave(db_conexion, repo, fusionar, par, jugar, sacado):
    """A uno lo sacaron de un partido que jugo el otro: su tombstone sigue ocupando (idJugador, idPartido)."""
    queda, absorbido = par
    sigue = absorbido if sacado == "queda" else queda
    partido = jugar(queda, absorbido)
    jugar(sigue, id_partido=partido)
    [(sync_vivo,)] = _filas(db_conexion, "SELECT sync_id FROM jugadorPartido WHERE idJugador = ?", sigue)

    fusionar.ejecutar(queda, absorbido)

    assert _filas(
        db_conexion,
        "SELECT idJugador, sync_id, deleted_at IS NULL FROM jugadorPartido WHERE idPartido = ? AND deleted_at IS NULL",
        partido,
    ) == [(queda, sync_vivo, 1)]
    assert _filas(
        db_conexion, "SELECT idJugador FROM jugadorPartido WHERE idPartido = ? AND deleted_at IS NOT NULL", partido
    ) == [(absorbido,)]
    assert _filas(db_conexion, "PRAGMA foreign_key_check") == []


def test_si_falla_a_la_mitad_no_cambia_nada(db_conexion, repo, fusionar, par, jugar, monkeypatch):
    jugar(par[1])
    repo.link_to_club(JugadorClub("2022-01-01", None, par[1], 2))
    db_conexion.commit()
    antes = _foto(db_conexion)

    def _falla(_):
        raise PersistenciaError("disco lleno")

    monkeypatch.setattr(repo, "eliminar", _falla)  # es el ultimo paso: ya se movio todo
    with pytest.raises(PersistenciaError):
        fusionar.ejecutar(*par)

    assert _foto(db_conexion) == antes


def test_no_acepta_el_mismo_jugador_ni_uno_que_no_existe(fusionar, par):
    with pytest.raises(DatoInvalidoError):
        fusionar.vista_previa(par[0], par[0])
    for ids in ((par[0], 9999), (9999, par[0])):
        with pytest.raises(JugadorNoEncontradoError, match="9999"):
            fusionar.ejecutar(*ids)


def test_sugiere_los_que_se_llaman_igual_salvo_que_hayan_jugado_juntos(repo, par, jugar, crear_jugador):
    tercero = repo.guardar(crear_jugador(nombre="lucas ", apellido="Perez")).idJugador
    duplicados = ListarJugadoresDuplicadosUseCase(repo)

    def ids() -> set[frozenset[int]]:
        return {frozenset((d.uno.id, d.otro.id)) for d in duplicados.ejecutar()}

    assert ids() == {frozenset(par), frozenset((par[0], tercero)), frozenset((par[1], tercero))}
    jugar(*par)
    assert ids() == {frozenset((par[0], tercero)), frozenset((par[1], tercero))}


def test_los_parecidos_se_sugieren_solo_dentro_del_mismo_club(repo, crear_jugador, jugar):
    def en_club(nombre: str, id_club: int | None) -> int:
        id_jugador = repo.guardar(crear_jugador(nombre=nombre, apellido="Sauce")).idJugador
        if id_club:
            repo.link_to_club(JugadorClub("2026-01-01", None, id_jugador, id_club))
        return id_jugador

    corto, completo = en_club("Rami", 1), en_club("RAMIRO", 1)
    en_club("RAMIRO IVO", 2)  # otro club
    en_club("Ramiro Jose", None)  # dos sin club no son "del mismo club"
    en_club("Ramiro Luis", None)
    duplicados = ListarJugadoresDuplicadosUseCase(repo)

    assert [{d.uno.id, d.otro.id} for d in duplicados.ejecutar()] == [{corto, completo}]
    jugar(corto, completo)
    assert duplicados.ejecutar() == []
