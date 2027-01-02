"""Módulo de configuración de rutas del proyecto.

Dos grupos de rutas:

- Lo que viene con la app (scripts SQL, el front): se deriva de la ubicación de este archivo, así
  funciona desde el repo y desde la carpeta donde la instale el instalador.
- Lo que la app escribe (base, logs, sesión): va en `~/.statspro/`, la carpeta del usuario
  (US-109, AC15). Instalada en `Program Files` o `/opt` la app no puede escribir en su propia
  carpeta; y así una reinstalación o una actualización no pisan los datos.
"""

import os
import sys

RUTA_SRC = os.path.dirname(os.path.dirname(__file__))
MIGRATIONS_DIR = os.path.join(RUTA_SRC, "infraestructura", "persistencia", "sql", "migrations")
VISTA_SQL = os.path.join(RUTA_SRC, "infraestructura", "persistencia", "sql", "views.sql")
SEED_SQL = os.path.join(RUTA_SRC, "infraestructura", "persistencia", "sql", "seed.sql")
CLEAR_SQL = os.path.join(RUTA_SRC, "infraestructura", "persistencia", "sql", "limpieza.sql")

# El front compilado (US-242): en la app instalada va junto al codigo, y en el repo lo deja `npm run build`
FRONT_DIR = os.path.join(RUTA_SRC, "front") if hasattr(sys, "frozen") else os.path.join(RUTA_SRC, "..", "web", "out")

# Datos del usuario: en Windows, C:\Users\<usuario>\.statspro\; en Linux, /home/<usuario>/.statspro/
# STATSPRO_DATOS usa otra carpeta: con eso `make app_copia` prueba sobre una copia
DATOS_DIR = os.environ.get("STATSPRO_DATOS") or os.path.join(os.path.expanduser("~"), ".statspro")
DB_FILE = os.path.join(DATOS_DIR, "estadisticas.db")
LOG_DIR = os.path.join(DATOS_DIR, "logs")
APP_LOG_FILE = os.path.join(LOG_DIR, "app.log")
# Copias de la base (US-208 antes de migrar; despues US-402, US-410 y US-416)
BACKUPS_DIR = os.path.join(DATOS_DIR, "backups")
# Sesion recordada ("Recordarme", US-106)
SESSION_FILE = os.path.join(DATOS_DIR, "session.json")
# Ultimo chequeo de version nueva y version omitida (spike de aviso de version nueva)
AVISO_VERSION_FILE = os.path.join(DATOS_DIR, "aviso_version.json")
