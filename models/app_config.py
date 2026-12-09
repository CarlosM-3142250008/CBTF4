"""Carga de configuración externa para la aplicación.

Las credenciales no se guardan en el código ni dentro del ejecutable. Se leen,
en este orden:

1. Variables de entorno (útiles para instalaciones desatendidas).
2. ``config.json`` dentro de la carpeta privada de datos del usuario
   (``%LOCALAPPDATA%\\CBTF`` en Windows, o ``CBTF_DATA_DIR`` si se define).

El archivo de configuración no se incluye en el ejecutable ni en el
repositorio. Así, si alguien inspecciona el .exe, no encuentra la contraseña
de PostgreSQL ni las credenciales de Google.
"""

import json
import os
from functools import lru_cache

from models.rutas_app import ruta_config

_VARIABLES_DB = {
    "host": "CBTF_DB_HOST",
    "port": "CBTF_DB_PORT",
    "dbname": "CBTF_DB_NAME",
    "user": "CBTF_DB_USER",
    "password": "CBTF_DB_PASSWORD",
    "sslmode": "CBTF_DB_SSLMODE",
}


def _leer_json(ruta):
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        return datos if isinstance(datos, dict) else {}
    except FileNotFoundError:
        return {}
    except (OSError, ValueError):
        return {}


def _aplicar_variables_entorno(db):
    for clave, variable in _VARIABLES_DB.items():
        valor = os.environ.get(variable)
        if valor is not None and str(valor).strip() != "":
            db[clave] = str(valor).strip()

    if "port" in db:
        try:
            db["port"] = int(db["port"])
        except (TypeError, ValueError):
            db["port"] = 5432
    return db


@lru_cache(maxsize=1)
def obtener_config():
    datos = _leer_json(ruta_config())

    db = datos.get("db")
    if not isinstance(db, dict):
        db = {}
    db = _aplicar_variables_entorno(dict(db))

    drive = datos.get("drive")
    if not isinstance(drive, dict):
        drive = {}

    return {"db": db, "drive": drive}


def recargar_config():
    """Limpia la caché; se usa en pruebas o si cambia el archivo en caliente."""
    obtener_config.cache_clear()


def obtener_db_config():
    return dict(obtener_config().get("db") or {})


def configuracion_db_completa():
    db = obtener_db_config()
    return all(str(db.get(clave) or "").strip() for clave in ("host", "dbname", "user", "password"))


def obtener_drive_config():
    return dict(obtener_config().get("drive") or {})
