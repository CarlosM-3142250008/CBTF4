"""Redirige la salida del ejecutable sin consola a un archivo de registro.

También limita el tamaño del registro para que no crezca indefinidamente. No
se registran contraseñas ni tokens; solo mensajes de error y trazas normales.
"""

import os
import sys
from pathlib import Path


def _carpeta_datos():
    personalizada = os.environ.get("CBTF_DATA_DIR")
    if personalizada:
        return Path(personalizada).expanduser()
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    if base:
        return Path(base) / "CBTF"
    return Path.home() / ".cbtf"


def _limitar_registro(ruta, limite=5 * 1024 * 1024):
    try:
        if ruta.is_file() and ruta.stat().st_size > limite:
            respaldo = ruta.with_suffix(".log.1")
            if respaldo.exists():
                respaldo.unlink()
            ruta.replace(respaldo)
    except OSError:
        pass


try:
    carpeta = _carpeta_datos()
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta_log = carpeta / "cbtf.log"
    _limitar_registro(ruta_log)
    log = open(ruta_log, "a", encoding="utf-8", buffering=1)
    sys.stdout = log
    sys.stderr = log
except Exception:
    pass
