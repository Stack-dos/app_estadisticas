import sqlite3


def test_conexion(db_conexion):
    assert isinstance(db_conexion, sqlite3.Connection)


def test_select(db_conexion):
    db_conexion.row_factory = sqlite3.Row
    cursor = db_conexion.cursor()
    cursor.execute("SELECT * FROM v_partidos_resumen")
    partidos = cursor.fetchall()
    assert partidos is not None


def test_insert(db_conexion):
    db_conexion.row_factory = sqlite3.Row
    cursor = db_conexion.cursor()

    cursor.execute(
        """
        INSERT INTO jugador (nombre, apellido, anioNacimiento)
        VALUES ('Facundo', 'Campazzo', 1991)
    """
    )
    db_conexion.commit()  # Guardamos los cambios

    # Comprobamos que se guardó
    cursor.execute("SELECT * FROM jugador WHERE apellido = 'Campazzo'")
    facu = cursor.fetchone()
    assert facu["nombre"] == "Facundo"
    assert facu["apellido"] == "Campazzo"
    assert facu["anioNacimiento"] == 1991
