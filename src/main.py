"""Punto de entrada de StatsPro: abre la aplicacion de escritorio.

El armado vive en `infraestructura/escritorio.py`. Este archivo existe para que `python src/main.py`, el comando
`statspro` (`[project.scripts]` en pyproject.toml) y el ejecutable instalado abran la app de la misma forma.
"""

from infraestructura.escritorio import ejecutar


def main() -> None:
    """Abre la aplicacion y bloquea hasta que se cierra la ventana."""
    ejecutar()


if __name__ == "__main__":
    main()
