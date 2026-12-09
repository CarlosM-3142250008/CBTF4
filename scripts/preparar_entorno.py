"""Prepara la carpeta privada de datos antes de compilar o ejecutar.

- Crea ``%LOCALAPPDATA%\\CBTF`` (o ``CBTF_DATA_DIR``).
- Si no existe ``config.json`` y el repositorio conserva ``models/config.py``
  con la configuración de desarrollo, la copia a la carpeta privada.
- Copia ``credentials.json`` y ``token.json`` a nombres internos seguros.
- No imprime contraseñas ni tokens.
"""

import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from models.rutas_app import (  # noqa: E402
    carpeta_datos,
    ruta_config,
    ruta_google_credentials,
    ruta_google_token,
)


def _leer_config_desarrollo():
    try:
        from models.config import db_config

        return dict(db_config or {})
    except Exception:
        return {}


def preparar_config():
    destino = ruta_config()
    if destino.exists():
        print(f"config.json ya existe: {destino}")
        return True

    db = _leer_config_desarrollo()
    if not db:
        print(
            "No hay config.json ni models/config.py. "
            "Copia config.example.json y completa los datos reales."
        )
        return False

    datos = {
        "db": {
            "host": db.get("host", ""),
            "port": db.get("port", 5432),
            "dbname": db.get("dbname") or db.get("database", ""),
            "user": db.get("user", ""),
            "password": db.get("password", ""),
            "sslmode": db.get("sslmode", "require"),
        },
        "drive": {
            "carpeta_raiz_id": "18o8xOYT658ZUJJVI9KpkIoSLJgCKBYjm",
        },
    }
    try:
        with open(destino, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, indent=2, ensure_ascii=False)
        try:
            os.chmod(destino, 0o600)
        except OSError:
            pass
        print(f"config.json creado: {destino}")
        return True
    except OSError as error:
        print(f"No se pudo crear config.json: {error}")
        return False


def copiar_archivo(origen, destino, etiqueta):
    if destino.exists():
        print(f"{etiqueta} ya existe: {destino}")
        return True
    if not origen.exists():
        print(f"Aviso: no se encontró {etiqueta} en {origen}")
        return False
    try:
        shutil.copy2(origen, destino)
        try:
            os.chmod(destino, 0o600)
        except OSError:
            pass
        print(f"{etiqueta} preparado: {destino}")
        return True
    except OSError as error:
        print(f"No se pudo copiar {etiqueta}: {error}")
        return False


def main():
    carpeta_datos()
    ok_config = preparar_config()
    ok_credenciales = copiar_archivo(
        ROOT / "credentials.json",
        ruta_google_credentials(),
        "credenciales de Google",
    )
    copiar_archivo(
        ROOT / "token.json",
        ruta_google_token(),
        "token de Google",
    )
    return 0 if ok_config and ok_credenciales else 1


if __name__ == "__main__":
    raise SystemExit(main())
