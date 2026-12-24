"""Tests de integracion de ImportarListaBuenaFeUseCase sobre SQLite en memoria (US-212).

Prueban los cuatro criterios de aceptacion y casos borde contra repositorios reales:
- AC1: `preview()` devuelve nuevos, existentes, ambiguos, ausentes y que se crearia, sin persistir nada.
- AC2: `confirmar()` exige resolucion valida para cada ambiguo; si falta, no escribe nada.
- AC3: importar dos veces el mismo listado (Excel o PDF) es idempotente.
- AC4: el mismo jugador puede figurar en listas de distintas competencias o temporadas sin mezclarlas.
"""

import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from aplicacion.casos_uso.agregar_jugador_lista import AgregarJugadorAListaBuenaFeUseCase
from aplicacion.casos_uso.crear_categoria import CrearCategoriaUseCase
from aplicacion.casos_uso.crear_club import CrearClubUseCase
from aplicacion.casos_uso.crear_competencia import CrearCompetenciaUseCase
from aplicacion.casos_uso.desvincular_jugador_club import DesvincularJugadorDeClubUseCase
from aplicacion.casos_uso.importar_lista_buena_fe import ImportarListaBuenaFeUseCase
from aplicacion.casos_uso.inscribir_club_competencia import InscribirClubEnCompetenciaUseCase
from aplicacion.casos_uso.registrar_jugador import RegistrarJugadorUseCase
from aplicacion.casos_uso.vincular_jugador_club import VincularJugadorAClubUseCase
from aplicacion.dtos.categoria_dto import CrearCategoriaDTO
from aplicacion.dtos.club_dto import CrearClubDTO, DesvincularJugadorDTO, VincularJugadorClubDTO
from aplicacion.dtos.competencia_dto import CrearCompetenciaDTO
from aplicacion.dtos.ingest_dto import ListadoJugadoresDTO
from aplicacion.dtos.jugador_dto import CrearJugadorDTO
from dominio.exceptions import (
    CategoriaNoEncontradaError,
    ClubNoEncontradoError,
    CompetenciaNoEncontradaError,
    DatoInvalidoError,
    VinculoSuperpuestoError,
)
from dominio.repositorios.persistencia_error import PersistenciaError
from infraestructura.ingest.lectores import leer_listado
from infraestructura.persistencia.unidad_de_trabajo import SqliteUnidadDeTrabajo
from infraestructura.repositorios.sqlite_club_repositorio import SqliteClubRepositorio
from infraestructura.repositorios.sqlite_competencia_repositorio import SqliteCompetenciaRepositorio
from infraestructura.repositorios.sqlite_jugador_repositorio import SqliteJugadorRepositorio

FIXTURES_DIR = Path(__file__).parent / "fixtures"
FIXTURE_EXCEL = FIXTURES_DIR / "listado_jugadores_anonimo.xlsx"
FIXTURE_PDF = FIXTURES_DIR / "listado_jugadores_anonimo.pdf"


def _listado(club: str = "UNIVERSITARIO", nombres: tuple[str, ...] = ()) -> ListadoJugadoresDTO:
    """Arma un `ListadoJugadoresDTO` minimo para tests sin depender de un archivo en disco."""
    return ListadoJugadoresDTO(
        club=club,
        categoria="INFANTILES MIXTO",
        ciudad="CORDOBA",
        competencia="ASOCIATIVO",
        temporada="2026",
        organizador="ACBB",
        anio="2026",
        nombres=nombres,
    )


def _conteos_base(conexion: sqlite3.Connection) -> dict[str, int]:
    """Cuenta filas en todas las tablas que toca una importacion, para probar que no hubo cambios."""
    consultas = {
        "club": "SELECT COUNT(*) FROM club",
        "usuarioClub": "SELECT COUNT(*) FROM usuarioClub",
        "competenciaCategoria": "SELECT COUNT(*) FROM competenciaCategoria",
        "inscripcion": "SELECT COUNT(*) FROM inscripcion",
        "listaBuenaFe": "SELECT COUNT(*) FROM listaBuenaFe",
        "jugador": "SELECT COUNT(*) FROM jugador",
        "jugadorClub": "SELECT COUNT(*) FROM jugadorClub",
        "jugadorListaBuenaFe": "SELECT COUNT(*) FROM jugadorListaBuenaFe",
    }
    return {tabla: int(conexion.execute(sql).fetchone()[0]) for tabla, sql in consultas.items()}


@pytest.fixture
def env(db_conexion_sin_seed: sqlite3.Connection) -> SimpleNamespace:
    """Entorno con repositorios reales y casos de uso auxiliares sobre SQLite en memoria."""
    repo_club = SqliteClubRepositorio(db_conexion_sin_seed)
    repo_comp = SqliteCompetenciaRepositorio(db_conexion_sin_seed)
    repo_jug = SqliteJugadorRepositorio(db_conexion_sin_seed)
    uow = SqliteUnidadDeTrabajo(db_conexion_sin_seed)  # una sola, compartida (como en app.py)

    cat_u13 = CrearCategoriaUseCase(repo_comp, unidad_de_trabajo=uow).ejecutar(CrearCategoriaDTO(nombre="U13"))
    assert cat_u13 is not None
    comp_asoc = CrearCompetenciaUseCase(repo_comp, unidad_de_trabajo=uow).ejecutar(
        CrearCompetenciaDTO(nombre="Asociativo", anio=2026, idCategorias=[])
    )
    assert comp_asoc is not None

    return SimpleNamespace(
        conn=db_conexion_sin_seed,
        repo_club=repo_club,
        repo_comp=repo_comp,
        repo_jug=repo_jug,
        uc=ImportarListaBuenaFeUseCase(repo_club, repo_comp, repo_jug, uow),
        crear_club=CrearClubUseCase(repo_club, unidad_de_trabajo=uow),
        crear_comp=CrearCompetenciaUseCase(repo_comp, unidad_de_trabajo=uow),
        crear_cat=CrearCategoriaUseCase(repo_comp, unidad_de_trabajo=uow),
        inscribir=InscribirClubEnCompetenciaUseCase(repo_comp, repo_club, unidad_de_trabajo=uow),
        registrar_jug=RegistrarJugadorUseCase(repo_jug, unidad_de_trabajo=uow),
        vincular=VincularJugadorAClubUseCase(repo_jug, repo_club, unidad_de_trabajo=uow),
        desvincular=DesvincularJugadorDeClubUseCase(repo_jug, unidad_de_trabajo=uow),
        agregar_lista=AgregarJugadorAListaBuenaFeUseCase(repo_comp, repo_jug, unidad_de_trabajo=uow),
        id_cat=cat_u13.idCategoria,
        id_comp=comp_asoc.idCompetencia,
    )


def test_preview_no_persiste_nada_y_avisa_todo_lo_que_se_crearia(env: SimpleNamespace) -> None:
    """AC1: con club nuevo y categoria no habilitada, preview informa todo sin escribir una sola fila."""
    listado = leer_listado(FIXTURE_EXCEL)
    antes = _conteos_base(env.conn)

    vista = env.uc.preview(listado, env.id_comp, env.id_cat)

    assert vista.nombre_club == listado.club
    assert vista.id_club is None
    assert vista.creara_club is True
    assert vista.habilitara_categoria is True
    assert vista.creara_inscripcion is True
    assert len(vista.nuevos) == len(listado.nombres) == 20
    assert vista.existentes == ()
    assert vista.ambiguos == ()
    assert vista.ausentes_en_archivo == ()
    assert vista.tiene_ambiguos is False
    assert _conteos_base(env.conn) == antes


def test_confirmar_fixture_crea_club_sin_usuario_habilita_categoria_y_carga_lista(
    env: SimpleNamespace, registros_log: list
) -> None:
    """Confirmar el fixture crea club sin vinculo con usuario, habilita categoria, inscribe y carga los 20 jugadores."""
    listado = leer_listado(FIXTURE_EXCEL)

    res = env.uc.confirmar(listado, env.id_comp, env.id_cat, fecha_presentacion="2026-04-01")

    assert res.club_creado is True
    assert res.categoria_habilitada is True
    assert res.inscripcion_creada is True
    assert len(res.jugadores_creados) == 20
    assert res.jugadores_revinculados == ()
    assert len(res.jugadores_agregados_a_lista) == 20
    assert res.jugadores_ya_en_lista == ()
    assert res.ausentes_en_archivo == ()

    # El club creado por importacion no queda vinculado a ningun usuario (regla US-108 / US-212).
    assert env.repo_club.tiene_usuarios(res.id_club) is False
    assert any(c.idCategoria == env.id_cat for c in env.repo_comp.obtener_categorias_de_competencia(env.id_comp))

    lista = env.repo_comp.obtener_lista_por_inscripcion(res.id_inscripcion)
    assert lista is not None
    assert lista.fechaPresentacion == "2026-04-01"
    assert len(env.repo_comp.obtener_jugadores_lista(res.id_lista_buena_fe)) == 20
    assert all(j.anioNacimiento is None for j in res.jugadores_creados)
    assert any(getattr(r, "evento", None) == "lista_buena_fe_importada" for r in registros_log)


def test_idempotencia_importar_dos_veces_excel_y_pdf_no_duplica(env: SimpleNamespace) -> None:
    """AC3: importar dos veces el mismo listado (Excel y luego PDF) no duplica jugadores ni filas en la lista."""
    listado_excel = leer_listado(FIXTURE_EXCEL)
    listado_pdf = leer_listado(FIXTURE_PDF)

    primero = env.uc.confirmar(listado_excel, env.id_comp, env.id_cat, fecha_presentacion="2026-04-01")
    conteos_tras_primero = _conteos_base(env.conn)

    vista_segunda = env.uc.preview(listado_excel, env.id_comp, env.id_cat)
    assert vista_segunda.creara_club is False
    assert vista_segunda.habilitara_categoria is False
    assert vista_segunda.creara_inscripcion is False
    assert vista_segunda.nuevos == ()
    assert len(vista_segunda.existentes) == 20
    assert all(e.ya_en_lista and not e.requiere_revincular for e in vista_segunda.existentes)
    assert vista_segunda.ausentes_en_archivo == ()

    segundo = env.uc.confirmar(listado_pdf, env.id_comp, env.id_cat, fecha_presentacion="2026-04-02")
    assert segundo.id_club == primero.id_club
    assert segundo.id_inscripcion == primero.id_inscripcion
    assert segundo.id_lista_buena_fe == primero.id_lista_buena_fe
    assert segundo.club_creado is False
    assert segundo.categoria_habilitada is False
    assert segundo.inscripcion_creada is False
    assert segundo.jugadores_creados == ()
    assert segundo.jugadores_agregados_a_lista == ()
    assert len(segundo.jugadores_ya_en_lista) == 20
    assert _conteos_base(env.conn) == conteos_tras_primero


def test_listas_separadas_mismo_jugador_en_dos_competencias_no_toca_la_otra(env: SimpleNamespace) -> None:
    """AC4: importar en otra competencia o temporada reutiliza los jugadores y deja intacta la primera lista."""
    comp_prov = env.crear_comp.ejecutar(CrearCompetenciaDTO(nombre="Provincial", anio=2026, idCategorias=[env.id_cat]))
    assert comp_prov is not None

    listado_asoc = _listado(nombres=("GOMEZ, LUCAS", "PEREZ, JUAN"))
    res_asoc = env.uc.confirmar(listado_asoc, env.id_comp, env.id_cat, fecha_presentacion="2026-03-01")

    listado_prov = _listado(nombres=("PEREZ, JUAN", "DIAZ, MATEO"))
    vista_prov = env.uc.preview(listado_prov, comp_prov.idCompetencia, env.id_cat)
    assert vista_prov.creara_club is False
    assert vista_prov.habilitara_categoria is False
    assert vista_prov.creara_inscripcion is True
    assert len(vista_prov.existentes) == 1
    assert vista_prov.existentes[0].ya_en_lista is False
    assert len(vista_prov.nuevos) == 1

    res_prov = env.uc.confirmar(listado_prov, comp_prov.idCompetencia, env.id_cat, fecha_presentacion="2026-04-01")
    assert res_prov.id_club == res_asoc.id_club
    assert res_prov.id_inscripcion != res_asoc.id_inscripcion
    assert res_prov.id_lista_buena_fe != res_asoc.id_lista_buena_fe
    assert len(res_prov.jugadores_creados) == 1
    assert len(res_prov.jugadores_agregados_a_lista) == 2

    # La lista del Asociativo sigue intacta con sus 2 jugadores originales, y en total hay 3 jugadores en la base.
    ids_asoc = {j.idJugador for j in env.repo_comp.obtener_jugadores_lista(res_asoc.id_lista_buena_fe)}
    ids_prov = {j.idJugador for j in env.repo_comp.obtener_jugadores_lista(res_prov.id_lista_buena_fe)}
    assert len(ids_asoc) == 2
    assert len(ids_prov) == 2
    assert len(ids_asoc & ids_prov) == 1
    assert _conteos_base(env.conn)["jugador"] == 3


def test_ambiguos_sin_resolucion_no_confirma_ni_persiste_nada(env: SimpleNamespace) -> None:
    """AC2: si hay ambiguos y falta elegir alguno (o la eleccion es invalida), no se persiste ningun cambio."""
    club = env.crear_club.ejecutar(CrearClubDTO(nombre="Atenas"), idUsuario=None)
    assert club is not None
    j1 = env.registrar_jug.ejecutar(CrearJugadorDTO(nombre="Juan", apellido="Garcia", anioNacimiento=2012))
    j2 = env.registrar_jug.ejecutar(CrearJugadorDTO(nombre="Juan", apellido="Garcia", anioNacimiento=2013))
    assert j1 is not None and j2 is not None
    env.vincular.ejecutar(VincularJugadorClubDTO(idJugador=j1.id, idClub=club.idClub, fechaDesde="2025-01-01"))
    env.vincular.ejecutar(VincularJugadorClubDTO(idJugador=j2.id, idClub=club.idClub, fechaDesde="2025-01-01"))

    listado = _listado(club="ATENAS", nombres=("LOPEZ, TOMAS", "GARCIA, JUAN"))
    vista = env.uc.preview(listado, env.id_comp, env.id_cat)
    assert vista.tiene_ambiguos is True
    assert len(vista.ambiguos) == 1
    assert vista.ambiguos[0].indice == 1
    assert {c.jugador.id for c in vista.ambiguos[0].candidatos} == {j1.id, j2.id}

    antes = _conteos_base(env.conn)
    with pytest.raises(DatoInvalidoError, match="ambiguo"):
        env.uc.confirmar(listado, env.id_comp, env.id_cat)
    assert _conteos_base(env.conn) == antes

    # Tampoco acepta un idJugador que no este entre los candidatos.
    with pytest.raises(DatoInvalidoError, match="candidato"):
        env.uc.confirmar(listado, env.id_comp, env.id_cat, resoluciones_ambiguos={1: 9999})
    assert _conteos_base(env.conn) == antes


def test_ambiguo_resuelto_eligiendo_candidato_y_eligiendo_otro_jugador(env: SimpleNamespace) -> None:
    """AC2: elegir un candidato lo agrega (y revincula si hace falta); elegir None da de alta un jugador nuevo."""
    club = env.crear_club.ejecutar(CrearClubDTO(nombre="Atenas"), idUsuario=None)
    assert club is not None
    j1 = env.registrar_jug.ejecutar(CrearJugadorDTO(nombre="Juan", apellido="Garcia", anioNacimiento=2012))
    j2 = env.registrar_jug.ejecutar(CrearJugadorDTO(nombre="Juan", apellido="Garcia", anioNacimiento=2010))
    assert j1 is not None and j2 is not None
    env.vincular.ejecutar(VincularJugadorClubDTO(idJugador=j1.id, idClub=club.idClub, fechaDesde="2025-01-01"))
    env.vincular.ejecutar(VincularJugadorClubDTO(idJugador=j2.id, idClub=club.idClub, fechaDesde="2025-01-01"))
    env.desvincular.ejecutar(DesvincularJugadorDTO(idJugador=j2.id, fechaHasta="2025-12-31"))

    listado = _listado(club="ATENAS", nombres=("GARCIA, JUAN",))
    vista = env.uc.preview(listado, env.id_comp, env.id_cat)
    amb = vista.ambiguos[0]
    por_id = {c.jugador.id: c for c in amb.candidatos}
    assert por_id[j1.id].tiene_vinculo_vigente is True
    assert por_id[j2.id].tiene_vinculo_vigente is False

    # Caso A: elegimos al candidato j2 (desvinculado) -> lo revincula y agrega a la lista sin crear jugador nuevo.
    res_cand = env.uc.confirmar(
        listado,
        env.id_comp,
        env.id_cat,
        resoluciones_ambiguos={amb.indice: j2.id},
        fecha_presentacion="2026-03-01",
    )
    assert res_cand.jugadores_creados == ()
    assert res_cand.ids_por_indice == (j2.id,)
    assert [j.id for j in res_cand.jugadores_revinculados] == [j2.id]
    assert [j.id for j in res_cand.jugadores_agregados_a_lista] == [j2.id]
    assert env.repo_jug.club_activo(j2.id) is not None

    # Caso B: en otra competencia elegimos None ("es otro jugador") -> crea un tercer Juan Garcia.
    comp2 = env.crear_comp.ejecutar(CrearCompetenciaDTO(nombre="Provincial", anio=2026, idCategorias=[env.id_cat]))
    assert comp2 is not None
    res_nuevo = env.uc.confirmar(
        listado,
        comp2.idCompetencia,
        env.id_cat,
        resoluciones_ambiguos={0: None},
        fecha_presentacion="2026-04-01",
    )
    assert len(res_nuevo.jugadores_creados) == 1
    nuevo_id = res_nuevo.jugadores_creados[0].id
    assert nuevo_id not in {j1.id, j2.id}
    assert res_nuevo.ids_por_indice == (nuevo_id,)
    assert [j.id for j in res_nuevo.jugadores_agregados_a_lista] == [nuevo_id]


def test_jugadores_que_estaban_en_lista_y_no_vienen_en_archivo_no_se_quitan(env: SimpleNamespace) -> None:
    """Regla US-212: quienes ya estaban en la lista y no vienen en el archivo permanecen y se informan."""
    res_inicial = env.uc.confirmar(
        _listado(nombres=("ALVAREZ, BRUNO", "BENITEZ, CARLOS", "CASTRO, DIEGO")),
        env.id_comp,
        env.id_cat,
        fecha_presentacion="2026-03-01",
    )
    assert len(res_inicial.jugadores_agregados_a_lista) == 3

    listado_parcial = _listado(nombres=("ALVAREZ, BRUNO", "DOMINGUEZ, EMILIO"))
    vista = env.uc.preview(listado_parcial, env.id_comp, env.id_cat)
    assert [j.apellido for j in vista.ausentes_en_archivo] == ["BENITEZ", "CASTRO"]

    res_parcial = env.uc.confirmar(listado_parcial, env.id_comp, env.id_cat, fecha_presentacion="2026-04-01")
    assert [j.apellido for j in res_parcial.jugadores_creados] == ["DOMINGUEZ"]
    assert [j.apellido for j in res_parcial.jugadores_ya_en_lista] == ["ALVAREZ"]
    assert [j.apellido for j in res_parcial.ausentes_en_archivo] == ["BENITEZ", "CASTRO"]
    # Los 3 originales siguen en la lista + el nuevo = 4 en total.
    assert len(env.repo_comp.obtener_jugadores_lista(res_parcial.id_lista_buena_fe)) == 4


def test_existente_sin_vinculo_vigente_se_revincula_al_confirmar(env: SimpleNamespace) -> None:
    """Un jugador conocido del club cuyo vinculo estaba cerrado se revincula y entra a la lista."""
    club = env.crear_club.ejecutar(CrearClubDTO(nombre="Instituto"), idUsuario=None)
    assert club is not None
    jug = env.registrar_jug.ejecutar(CrearJugadorDTO(nombre="Franco", apellido="Rojas", anioNacimiento=2012))
    assert jug is not None
    env.vincular.ejecutar(VincularJugadorClubDTO(idJugador=jug.id, idClub=club.idClub, fechaDesde="2025-01-01"))
    env.desvincular.ejecutar(DesvincularJugadorDTO(idJugador=jug.id, fechaHasta="2025-12-15"))

    listado = _listado(club="INSTITUTO", nombres=("ROJAS, FRANCO",))
    vista = env.uc.preview(listado, env.id_comp, env.id_cat)
    assert len(vista.existentes) == 1
    assert vista.existentes[0].requiere_revincular is True
    assert vista.existentes[0].ya_en_lista is False

    # Si la fecha de presentacion es anterior al cierre del vinculo previo, falla antes de persistir nada.
    antes = _conteos_base(env.conn)
    with pytest.raises(VinculoSuperpuestoError):
        env.uc.confirmar(listado, env.id_comp, env.id_cat, fecha_presentacion="2025-06-01")
    assert _conteos_base(env.conn) == antes

    res = env.uc.confirmar(listado, env.id_comp, env.id_cat, fecha_presentacion="2026-03-10")
    assert res.jugadores_creados == ()
    assert [j.id for j in res.jugadores_revinculados] == [jug.id]
    assert [j.id for j in res.jugadores_agregados_a_lista] == [jug.id]
    assert res.ids_por_indice == (jug.id,)
    club_activo = env.repo_jug.club_activo(jug.id)
    assert club_activo is not None and club_activo.idClub == club.idClub


def test_id_club_explicito_permite_sobrescribir_sugerencia_del_titulo(env: SimpleNamespace) -> None:
    """Cuando se pasa `id_club`, se usa ese club aunque su nombre difiera del titulo del archivo."""
    club = env.crear_club.ejecutar(CrearClubDTO(nombre="Club Atletico Universitario"), idUsuario=None)
    assert club is not None

    listado = _listado(club="UNIVERSITARIO", nombres=("MARTINEZ, SANTIAGO",))
    vista = env.uc.preview(listado, env.id_comp, env.id_cat, id_club=club.idClub)
    assert vista.creara_club is False
    assert vista.id_club == club.idClub
    assert vista.nombre_club == "Club Atletico Universitario"

    res = env.uc.confirmar(listado, env.id_comp, env.id_cat, id_club=club.idClub, fecha_presentacion="2026-04-01")
    assert res.id_club == club.idClub
    assert res.club_creado is False
    assert _conteos_base(env.conn)["club"] == 1


def test_mismo_nombre_en_otro_club_crea_jugador_distinto(env: SimpleNamespace) -> None:
    """Dos jugadores con igual nombre en clubes distintos son personas distintas (regla US-211 / US-212)."""
    res_a = env.uc.confirmar(
        _listado(club="CLUB A", nombres=("PEREZ, JUAN",)),
        env.id_comp,
        env.id_cat,
        fecha_presentacion="2026-03-01",
    )
    res_b = env.uc.confirmar(
        _listado(club="CLUB B", nombres=("PEREZ, JUAN",)),
        env.id_comp,
        env.id_cat,
        fecha_presentacion="2026-03-01",
    )

    assert res_a.jugadores_creados[0].id != res_b.jugadores_creados[0].id
    assert _conteos_base(env.conn)["jugador"] == 2


def test_nombres_repetidos_en_mismo_archivo_no_duplican_ni_fallan(env: SimpleNamespace) -> None:
    """Un nombre repetido dentro del mismo listado se da de alta una sola vez."""
    listado = _listado(nombres=("PEREZ, JUAN", "PÉREZ, JUAN", "GOMEZ, LUCAS"))

    vista = env.uc.preview(listado, env.id_comp, env.id_cat)
    assert len(vista.nuevos) == 2
    # F07: el repetido ya no se descarta en silencio, la vista previa lo muestra
    assert [(r.indice, r.indice_primero, r.nombre_completo) for r in vista.repetidos] == [(1, 0, "JUAN PÉREZ")]

    res = env.uc.confirmar(listado, env.id_comp, env.id_cat, fecha_presentacion="2026-04-01")
    assert len(res.jugadores_creados) == 2
    assert len(res.jugadores_agregados_a_lista) == 2
    # US-216: el repetido apunta al mismo jugador que su primera aparicion
    perez, gomez = (j.id for j in res.jugadores_creados)
    assert res.ids_por_indice == (perez, perez, gomez)


def test_repetido_marcado_como_otro_jugador_se_da_de_alta(env: SimpleNamespace) -> None:
    """F07: dos chicos distintos con el mismo nombre en el archivo; el entrenador marca el segundo como otro."""
    listado = _listado(nombres=("INVENTADO, TOMAS", "GOMEZ, LUCAS", "INVENTADO, TOMAS"))

    res = env.uc.confirmar(listado, env.id_comp, env.id_cat, fecha_presentacion="2026-04-01", repetidos_son_otros=[2])

    assert [j.nombre_completo for j in res.jugadores_creados] == ["TOMAS INVENTADO", "LUCAS GOMEZ", "TOMAS INVENTADO"]
    assert res.ids_por_indice == tuple(j.id for j in res.jugadores_creados)
    assert len({j.id for j in res.jugadores_agregados_a_lista}) == 3


def test_repetido_de_un_jugador_existente_aparece_en_la_vista_previa(env: SimpleNamespace) -> None:
    """F07: el archivo trae dos veces a un jugador que el club ya tiene."""
    listado = _listado(nombres=("INVENTADO, TOMAS",))
    env.uc.confirmar(listado, env.id_comp, env.id_cat, fecha_presentacion="2026-04-01")

    vista = env.uc.preview(_listado(nombres=("INVENTADO, TOMAS", "INVENTADO, TOMAS")), env.id_comp, env.id_cat)

    assert len(vista.existentes) == 1
    assert [(r.indice, r.indice_primero) for r in vista.repetidos] == [(1, 0)]


def test_repetidos_son_otros_con_una_fila_que_no_es_repetida_se_rechaza(env: SimpleNamespace) -> None:
    listado = _listado(nombres=("INVENTADO, TOMAS", "GOMEZ, LUCAS"))
    antes = _conteos_base(env.conn)

    with pytest.raises(DatoInvalidoError, match="no son nombres repetidos"):
        env.uc.confirmar(listado, env.id_comp, env.id_cat, fecha_presentacion="2026-04-01", repetidos_son_otros=[1])
    assert _conteos_base(env.conn) == antes


def test_errores_de_validacion(env: SimpleNamespace) -> None:
    """Valida existencia de competencia, categoria, club explicito, formato de nombre y fecha."""
    listado_ok = _listado(nombres=("PEREZ, JUAN",))

    with pytest.raises(CompetenciaNoEncontradaError):
        env.uc.preview(listado_ok, 999, env.id_cat)

    with pytest.raises(CategoriaNoEncontradaError):
        env.uc.preview(listado_ok, env.id_comp, 999)

    with pytest.raises(ClubNoEncontradoError):
        env.uc.preview(listado_ok, env.id_comp, env.id_cat, id_club=999)

    with pytest.raises(DatoInvalidoError):
        env.uc.preview(_listado(nombres=("JUAN PEREZ SIN COMA",)), env.id_comp, env.id_cat)

    with pytest.raises(DatoInvalidoError):
        env.uc.confirmar(listado_ok, env.id_comp, env.id_cat, fecha_presentacion="01/04/2026")


class _JugadorQueFallaAlVincular(SqliteJugadorRepositorio):
    """Simula que la base falla al vincular el tercer jugador, con la importacion ya por la mitad."""

    def __init__(self, conexion: sqlite3.Connection) -> None:
        super().__init__(conexion)
        self.vinculos = 0

    def link_to_club(self, jc):
        self.vinculos += 1
        if self.vinculos == 3:
            raise PersistenciaError("No se pudo vincular el jugador con el club.")
        return super().link_to_club(jc)


def test_si_falla_a_la_mitad_no_queda_nada_y_reimportar_no_duplica(env: SimpleNamespace) -> None:
    """F08: un corte a mitad de `confirmar` deja la base como estaba, y reimportar crea a cada jugador una vez."""
    nombres = ("INVENTADO, ZOILO", "FICTICIO, ANA", "SUPUESTO, BETO")
    listado = _listado(nombres=nombres)
    antes = _conteos_base(env.conn)
    repo_que_falla = _JugadorQueFallaAlVincular(env.conn)
    uc = ImportarListaBuenaFeUseCase(env.repo_club, env.repo_comp, repo_que_falla, SqliteUnidadDeTrabajo(env.conn))

    with pytest.raises(PersistenciaError, match="No se pudo vincular"):
        uc.confirmar(listado, env.id_comp, env.id_cat, fecha_presentacion="2026-04-01")

    assert _conteos_base(env.conn) == antes
    assert not env.conn.in_transaction

    res = env.uc.confirmar(listado, env.id_comp, env.id_cat, fecha_presentacion="2026-04-01")
    assert len(res.jugadores_creados) == 3
    assert _conteos_base(env.conn)["jugador"] == antes["jugador"] + 3
