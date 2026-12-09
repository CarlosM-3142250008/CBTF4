"""Aprovisionamiento automático de la configuración del ejecutable.

El ejecutable distribuible incluye un paquete cifrado con la configuración de
PostgreSQL y las credenciales de Google. En el primer arranque, si los archivos
no existen en la carpeta privada del usuario, se descifran y se escriben con
permisos restringidos. Así el usuario solo tiene que ejecutar el ``.exe``.

La clave de descifrado viaja dentro del propio ejecutable: esto evita que los
secretos aparezcan como texto plano en el archivo, pero no los protege frente a
alguien que analice el binario a fondo. Para una distribución pública conviene
custodiar las credenciales en un servidor.
"""

import json
import os
import tempfile

from cryptography.fernet import Fernet, InvalidToken

from models.rutas_app import (
    carpeta_datos,
    ruta_config,
    ruta_google_credentials,
    ruta_google_token,
    ruta_recurso,
)

_NOMBRE_PAQUETE = "datos_portables.bin"
_NOMBRE_CLAVE = "clave_portable.bin"


def _buscar_recurso(nombre):
    """Busca el archivo dentro del ejecutable o en ``packaging`` al depurar."""

    for candidato in (ruta_recurso(nombre), ruta_recurso("packaging", nombre)):
        if candidato.is_file():
            return candidato
    return None


def _leer_json(ruta):
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def _config_valida(datos):
    db = datos.get("db") if isinstance(datos, dict) else None
    return isinstance(db, dict) and all(
        str(db.get(clave) or "").strip()
        for clave in ("host", "dbname", "user", "password")
    )


def _credenciales_validas(datos):
    return isinstance(datos, dict) and (
        isinstance(datos.get("installed"), dict)
        or isinstance(datos.get("web"), dict)
    )


def _token_valido(datos):
    return isinstance(datos, dict) and bool(
        datos.get("refresh_token") or datos.get("token")
    )


def _escribir_json(ruta, datos):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporal = tempfile.mkstemp(
        prefix=f".{ruta.name}.", suffix=".tmp", dir=str(ruta.parent)
    )
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, indent=2, ensure_ascii=False)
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


def _cargar_paquete():
    paquete = _buscar_recurso(_NOMBRE_PAQUETE)
    clave = _buscar_recurso(_NOMBRE_CLAVE)
    if paquete is None or clave is None:
        return None

    try:
        descifrado = Fernet(clave.read_bytes().strip()).decrypt(
            paquete.read_bytes()
        )
        datos = json.loads(descifrado.decode("utf-8"))
    except (OSError, ValueError, InvalidToken):
        return None
    return datos if isinstance(datos, dict) else None


def provisionar_si_falta():
    """Crea la configuración local a partir del paquete interno del .exe.

    Devuelve ``True`` si al terminar hay configuración y credenciales válidas.
    No sobrescribe archivos válidos que ya existan: así se puede usar una
    configuración local distinta sin que el ejecutable la reemplace.
    """

    config = ruta_config()
    credenciales = ruta_google_credentials()
    token = ruta_google_token()

    necesita_config = not _config_valida(_leer_json(config))
    necesita_credenciales = not _credenciales_validas(_leer_json(credenciales))
    necesita_token = not _token_valido(_leer_json(token))

    if not (necesita_config or necesita_credenciales or necesita_token):
        return True

    paquete = _cargar_paquete()
    if paquete is None:
        return False

    try:
        carpeta_datos()
        if necesita_config:
            datos_config = paquete.get("config")
            if not _config_valida(datos_config):
                return False
            _escribir_json(config, datos_config)
            print(f"--> Configuración preparada en {config}")

        if necesita_credenciales:
            datos_credenciales = paquete.get("google_credentials")
            if not _credenciales_validas(datos_credenciales):
                return False
            _escribir_json(credenciales, datos_credenciales)
            print(f"--> Credenciales de Google preparadas en {credenciales}")

        if necesita_token:
            datos_token = paquete.get("google_token")
            if _token_valido(datos_token):
                _escribir_json(token, datos_token)
                print(f"--> Token de Google preparado en {token}")
    except OSError as error:
        print(f"--> No se pudo preparar la configuración automática: {error}")
        return False

    return _config_valida(_leer_json(config)) and _credenciales_validas(
        _leer_json(credenciales)
    )
