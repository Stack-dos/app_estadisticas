"""La regla de la unidad de trabajo (F08), chequeada leyendo el codigo con `ast` (sin ejecutarlo).

1. Los repositorios escriben pero no confirman: nada de `commit()`, `rollback()` ni `with self.conexion:`.
2. Todo metodo publico de un caso de uso que termina escribiendo en un repositorio abre
   `self._unidad_de_trabajo.transaccion()`. Si se olvida, lo que escribe no se confirma nunca.
"""

import ast
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2] / "src"
REPOSITORIOS = sorted((RAIZ / "infraestructura" / "repositorios").glob("sqlite_*.py"))
CASOS_DE_USO = sorted((RAIZ / "aplicacion" / "casos_uso").glob("*.py"))
SQL_QUE_ESCRIBE = re.compile(r"\b(INSERT|UPDATE|DELETE)\b")


def _clases(ruta: Path) -> list[ast.ClassDef]:
    return [n for n in ast.parse(ruta.read_text(encoding="utf-8")).body if isinstance(n, ast.ClassDef)]


def _metodos(clase: ast.ClassDef) -> dict[str, ast.FunctionDef]:
    return {m.name: m for m in clase.body if isinstance(m, ast.FunctionDef)}


def _llamadas_a_self(metodo: ast.FunctionDef) -> set[str]:
    """Nombres de `self.<metodo>(...)` que llama."""
    return {
        n.func.attr
        for n in ast.walk(metodo)
        if isinstance(n, ast.Call)
        and isinstance(n.func, ast.Attribute)
        and isinstance(n.func.value, ast.Name)
        and n.func.value.id == "self"
    }


def _cierre(metodos: dict[str, ast.FunctionDef], directos: set[str]) -> set[str]:
    """Agrega los metodos que llegan a uno de `directos` llamando a otros metodos de la misma clase."""
    resultado = set(directos)
    cambio = True
    while cambio:
        cambio = False
        for nombre, metodo in metodos.items():
            if nombre not in resultado and _llamadas_a_self(metodo) & resultado:
                resultado.add(nombre)
                cambio = True
    return resultado


def _metodos_que_escriben_en_repositorios() -> set[str]:
    escriben: set[str] = set()
    for ruta in REPOSITORIOS:
        texto = ruta.read_text(encoding="utf-8")
        for clase in _clases(ruta):
            metodos = _metodos(clase)
            directos = {
                nombre
                for nombre, m in metodos.items()
                if SQL_QUE_ESCRIBE.search(ast.get_source_segment(texto, m) or "")
                or "registrar_outbox(" in (ast.get_source_segment(texto, m) or "")
            }
            escriben |= {n for n in _cierre(metodos, directos) if not n.startswith("_")}
    return escriben


def test_los_repositorios_no_confirman():
    prohibido = re.compile(r"\.(commit|rollback)\(|with self\.conexion\b")
    encontrados = [
        f"{ruta.name}:{i}: {linea.strip()}"
        for ruta in REPOSITORIOS
        for i, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), start=1)
        if prohibido.search(linea)
    ]
    assert encontrados == [], "Los repositorios no confirman: lo hace la unidad de trabajo (F08)"


def test_la_deteccion_de_escrituras_encuentra_metodos_conocidos():
    """Si este test falla, la regla de abajo dejo de ver escrituras y pasaria siempre."""
    escriben = _metodos_que_escriben_en_repositorios()
    assert {"guardar", "guardar_con_entrenador", "inscribir_con_lista", "save_with_boxscore", "link_to_club"} <= (
        escriben
    )
    assert "buscar_por_id" not in escriben


def _escribe_directo(metodo: ast.FunctionDef, escrituras: set[str]) -> bool:
    """Llama a `self.<repo>.<metodo_que_escribe>(...)`, donde el atributo es un repositorio."""
    for n in ast.walk(metodo):
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr in escrituras
            and isinstance(n.func.value, ast.Attribute)
            and isinstance(n.func.value.value, ast.Name)
            and n.func.value.value.id == "self"
            and "repo" in n.func.value.attr
        ):
            return True
    return False


def _abre_transaccion(metodo: ast.FunctionDef) -> bool:
    return any(
        isinstance(n, ast.With)
        and any(
            isinstance(item.context_expr, ast.Call)
            and isinstance(item.context_expr.func, ast.Attribute)
            and item.context_expr.func.attr == "transaccion"
            for item in n.items
        )
        for n in ast.walk(metodo)
    )


def test_los_casos_de_uso_que_escriben_abren_una_transaccion():
    escrituras = _metodos_que_escriben_en_repositorios()
    sin_transaccion = []
    revisados = 0
    for ruta in CASOS_DE_USO:
        for clase in _clases(ruta):
            metodos = _metodos(clase)
            directos = {nombre for nombre, m in metodos.items() if _escribe_directo(m, escrituras)}
            if not directos:
                continue
            revisados += 1
            for nombre in _cierre(metodos, directos):
                if nombre.startswith("_"):
                    continue  # los privados corren dentro de la transaccion del publico que los llama
                if not _abre_transaccion(metodos[nombre]):
                    sin_transaccion.append(f"{ruta.name}: {clase.name}.{nombre}")
    assert revisados >= 20, "La regla deberia revisar todos los casos de uso que escriben"
    assert sin_transaccion == [], "Estos metodos escriben sin `with self._unidad_de_trabajo.transaccion():`"
