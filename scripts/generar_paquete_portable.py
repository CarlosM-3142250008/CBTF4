"""Genera el paquete cifrado que se incrusta en el ejecutable.

Lee la configuración y las credenciales desde la carpeta privada del usuario,
las cifra con una clave nueva y escribe dos archivos dentro de ``packaging``:

- ``datos_portables.bin``: configuración de PostgreSQL, credenciales de Google
  y token, todo cifrado.
- ``clave_portable.bin``: clave de descifrado que viaja dentro del .exe.

La clave también queda dentro del ejecutable, por lo que esto evita exponer
secretos como texto plano, pero no sustituye a un backend seguro si el
ejecutable se distribuye públicamente.
"""

import json
import os
import sys
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PACKAGING = ROOT / "packaging"
PAQUETE = PACKAGING / "datos_portables.bin"
CLAVE = PACKAGING / "clave_portable.bin"


def _leer_json(ruta, etiqueta):
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
    except FileNotFoundError:
        raise SystemExit(f"Falta {etiqueta}: {ruta}") from None
    except (OSError, ValueError) as error:
        raise SystemExit(f"No se pudo leer {etiqueta}: {error}") from None
    if not isinstance(datos, dict):
        raise SystemExit(f"{etiqueta} no contiene un objeto JSON válido.")
    return datos


def _escribir_bytes(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporal = tempfile.mkstemp(
        prefix=f".{ruta.name}.", suffix=".tmp", dir=str(ruta.parent)
    )
    try:
        with os.fdopen(descriptor, "wb") as archivo:
            archivo.write(datos)
            archivo.flush()
            os.fsync(archivo.fileno())
        try:
            os.chmod(temporal, 0o600)
        except OSError:
            pass
        os.replace(temporal, ruta)
    finally:
        if os.path.exists(temporal):
            try:
                os.remove(temporal)
            except OSError:
                pass


def main():
    from models.rutas_app import (
        ruta_config,
        ruta_google_credentials,
        ruta_google_token,
    )

    config = _leer_json(ruta_config(), "config.json")
    credenciales = _leer_json(
        ruta_google_credentials(), "google_credentials.json"
    )

    db = config.get("db")
    if not isinstance(db, dict) or not all(
        str(db.get(clave) or "").strip()
        for clave in ("host", "dbname", "user", "password")
    ):
        raise SystemExit("config.json no tiene una sección db completa.")

    if not (
        isinstance(credenciales.get("installed"), dict)
        or isinstance(credenciales.get("web"), dict)
    ):
        raise SystemExit(
            "google_credentials.json no tiene la estructura esperada."
        )

    token = {}
    ruta_token = ruta_google_token()
    if ruta_token.is_file():
        token = _leer_json(ruta_token, "google_token.json")
    else:
        print(
            "Aviso: no hay token de Google; Drive pedirá iniciar sesión la "
            "primera vez."
        )

    payload = {
        "config": config,
        "google_credentials": credenciales,
    }
    if token:
        payload["google_token"] = token

    clave = Fernet.generate_key()
    contenido = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    cifrado = Fernet(clave).encrypt(contenido)
    comprobado = json.loads(Fernet(clave).decrypt(cifrado).decode("utf-8"))
    if comprobado != payload:
        raise SystemExit("La verificación interna del paquete cifrado falló.")

    _escribir_bytes(PAQUETE, cifrado)
    _escribir_bytes(CLAVE, clave)

    print(f"Paquete portátil generado: {PAQUETE} ({len(cifrado)} bytes)")
    print(f"Clave portátil generada: {CLAVE}")
    print("Contenido: configuración de PostgreSQL, credenciales y token.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
