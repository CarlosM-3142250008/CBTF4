"""Utilidades de contraseñas con PBKDF2-HMAC-SHA256.

El formato almacenado es::

    pbkdf2_sha256$<iteraciones>$<sal hexadecimal>$<hash hexadecimal>

Las contraseñas antiguas guardadas en texto plano se siguen aceptando una vez
para no dejar fuera a los usuarios existentes; al iniciar sesión se reemplazan
automáticamente por su hash. También existe ``scripts/migrar_passwords.py``
para hacer la conversión de todas las cuentas de una sola vez.
"""

import hashlib
import hmac
import os

PREFIJO = "pbkdf2_sha256"
ITERACIONES_ACTUALES = 600_000
_LARGO_SAL = 16
_LARGO_HASH = 32


def es_hash(valor):
    partes = str(valor or "").split("$")
    return len(partes) == 4 and partes[0] == PREFIJO and partes[1].isdigit()


def crear_hash(password, sal=None, iteraciones=ITERACIONES_ACTUALES):
    password = str(password or "")
    if not password:
        raise ValueError("La contraseña no puede estar vacía.")

    sal = sal or os.urandom(_LARGO_SAL)
    if isinstance(sal, str):
        sal = bytes.fromhex(sal)
    if len(sal) < _LARGO_SAL:
        raise ValueError("La sal es demasiado corta.")

    iteraciones = int(iteraciones)
    if iteraciones < 100_000:
        raise ValueError("El número de iteraciones es demasiado bajo.")

    derivada = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), sal, iteraciones, dklen=_LARGO_HASH
    )
    return f"{PREFIJO}${iteraciones}${sal.hex()}${derivada.hex()}"


def verificar_password(password, valor_almacenado):
    """Compara una contraseña con un hash PBKDF2 o con un valor legado."""
    password = str(password or "")
    almacenado = str(valor_almacenado or "")
    if not password or not almacenado:
        return False

    if not es_hash(almacenado):
        # Compatibilidad temporal con las contraseñas antiguas en texto plano.
        return hmac.compare_digest(almacenado, password)

    try:
        _, iteraciones_texto, sal_texto, hash_texto = almacenado.split("$", 3)
        iteraciones = int(iteraciones_texto)
        sal = bytes.fromhex(sal_texto)
        esperado = bytes.fromhex(hash_texto)
    except (TypeError, ValueError):
        return False

    if iteraciones <= 0 or not sal or not esperado:
        return False

    calculado = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), sal, iteraciones, dklen=len(esperado)
    )
    return hmac.compare_digest(calculado, esperado)


def necesita_rehash(valor_almacenado):
    if not es_hash(valor_almacenado):
        return True
    try:
        iteraciones = int(str(valor_almacenado).split("$", 3)[1])
    except (IndexError, ValueError):
        return True
    return iteraciones < ITERACIONES_ACTUALES
