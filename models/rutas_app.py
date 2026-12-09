"""Rutas de la aplicación para desarrollo y para el ejecutable empaquetado.

Los recursos de solo lectura (iconos, fuentes, imágenes) viven junto al código
o dentro del ejecutable. Los datos que la aplicación necesita escribir
(configuración, token de Google, archivos temporales y materiales) viven en la
carpeta privada del usuario, nunca dentro de la carpeta de instalación ni en
el directorio temporal de PyInstaller.
"""

import os
import sys
from pathlib import Path

NOMBRE_APP = "CBTF"


def es_frozen():
    """Indica si el código corre desde un ejecutable de PyInstaller."""
    return bool(getattr(sys, "frozen", False))


def carpeta_recursos():
    """Carpeta de recursos de solo lectura (assets, fuentes, iconos)."""
    if es_frozen():
        base = getattr(sys, "_MEIPASS", None)
        if base:
            return Path(base)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def ruta_recurso(*partes):
    return carpeta_recursos().joinpath(*partes)


def _base_datos_usuario():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            return Path(base)
        return Path.home() / "AppData" / "Local"
    base = os.environ.get("XDG_DATA_HOME")
    if base:
        return Path(base)
    return Path.home() / ".local" / "share"


def carpeta_datos():
    """Carpeta privada y escribible para los datos de la aplicación.

    ``CBTF_DATA_DIR`` permite usar una instalación portable o aislar las
    pruebas sin tocar los datos reales del usuario.
    """
    personalizada = os.environ.get("CBTF_DATA_DIR")
    base = Path(personalizada).expanduser() if personalizada else _base_datos_usuario() / NOMBRE_APP

    base.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(base, 0o700)
    except OSError:
        pass
    return base


def ruta_config():
    return carpeta_datos() / "config.json"


def ruta_google_credentials():
    return carpeta_datos() / "google_credentials.json"


def ruta_google_token():
    return carpeta_datos() / "google_token.json"


def carpeta_archivos_materiales():
    carpeta = carpeta_datos() / "archivos_materiales"
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta


def ruta_log():
    return carpeta_datos() / "cbtf.log"


def ruta_diagnostico():
    return carpeta_datos() / "diagnostico.txt"


def preparar_directorios():
    """Crea las carpetas de datos que la aplicación puede necesitar."""
    carpeta_datos()
    carpeta_archivos_materiales()
