"""Ayudante para armar PDFs de prueba sin otra libreria. Se importa directo, igual que `ayudantes_flet`."""

COLUMNAS_X = (20, 311, 400, 490)  # donde empieza cada columna, como en el PDF real del listado


def pdf_con_filas(*paginas: list[str | tuple[str, ...]]) -> bytes:
    """
    Arma un PDF A4 con una pagina por argumento y una fila de texto por renglon (Helvetica, WinAnsi).

    Cada pagina trae sus propias filas: para un listado de varias paginas, el test repite el encabezado (y el pie
    `Página 1 de 2`, si lo quiere) en cada una, como lo haria el PDF real (F13).

    Un str va desde el margen; una tupla pone cada celda en su columna (`COLUMNAS_X`). El byte 173 se declara como
    guion blando, asi pdfplumber lo devuelve como U+00AD, igual que en el PDF real. Con esta funcion se generaron
    los fixtures:
    - `listado_jugadores_anonimo.pdf`: los nombres del fixture de Excel, con estadisticas inventadas y el mismo
      cambio de orden que hay entre el PDF y el Excel reales.
    - `planilla_partido_anonima.pdf`: los datos del fixture de Excel, con las marcas que solo trae el PDF
      (entrenador, titulares y capitan) inventadas.
    """

    def texto_pdf(texto: str) -> bytes:
        return texto.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")

    def contenido(filas: list[str | tuple[str, ...]]) -> bytes:
        flujo = bytearray()
        for renglon, fila in enumerate(filas):
            celdas = zip(COLUMNAS_X, (fila,) if isinstance(fila, str) else fila, strict=False)
            for x, celda in celdas:
                flujo += b"BT /F1 9 Tf %d %d Td (%s) Tj ET\n" % (x, 800 - 15 * renglon, texto_pdf(celda))
        return b"<< /Length %d >>\nstream\n%s\nendstream" % (len(flujo), flujo)

    # Objetos 1 a 3: catalogo, arbol de paginas y fuente. Despues, por cada pagina, la pagina y su contenido.
    numeros_pagina = [4 + 2 * i for i in range(len(paginas))]
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [%s] /Count %d >>" % (b" ".join(b"%d 0 R" % n for n in numeros_pagina), len(paginas)),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica"
        b" /Encoding << /BaseEncoding /WinAnsiEncoding /Differences [173 /sfthyphen] >> >>",
    ]
    for numero, filas in zip(numeros_pagina, paginas, strict=True):
        objetos.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R"
            b" /Resources << /Font << /F1 3 0 R >> >> >>" % (numero + 1)
        )
        objetos.append(contenido(filas))
    pdf = bytearray(b"%PDF-1.4\n")
    posiciones = []
    for numero, objeto in enumerate(objetos, 1):
        posiciones.append(len(pdf))
        pdf += b"%d 0 obj\n%s\nendobj\n" % (numero, objeto)
    inicio_xref = len(pdf)
    pdf += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objetos) + 1)
    pdf += b"".join(b"%010d 00000 n \n" % posicion for posicion in posiciones)
    pdf += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objetos) + 1, inicio_xref)
    return bytes(pdf)
