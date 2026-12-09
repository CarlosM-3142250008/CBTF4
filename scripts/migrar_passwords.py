"""Convierte contraseñas legadas en texto plano a hashes PBKDF2.

Por defecto solo informa cuántas cuentas necesitan conversión. Para aplicar
los cambios::

    python scripts/migrar_passwords.py --aplicar

El script nunca imprime contraseñas ni hashes. Los usuarios también se
migran automáticamente al iniciar sesión con la versión nueva.
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from models.database_connection import Database_connection  # noqa: E402
from models.seguridad import crear_hash, es_hash  # noqa: E402

_SQL_LISTA = 'SELECT id_usuario, usuario, pass_hash FROM "CBTF".usuarios ORDER BY id_usuario;'
_SQL_UPDATE = 'UPDATE "CBTF".usuarios SET pass_hash = %s WHERE id_usuario = %s;'


def _clasificar(filas):
    pendientes = []
    ya_seguras = 0
    vacias = 0
    for fila in filas:
        valor = str(fila.get("pass_hash") or "")
        if not valor:
            vacias += 1
        elif es_hash(valor):
            ya_seguras += 1
        else:
            pendientes.append(fila)
    return pendientes, ya_seguras, vacias


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--aplicar",
        action="store_true",
        help="Escribe los hashes en la base; sin esta opción solo cuenta.",
    )
    args = parser.parse_args()

    db = Database_connection()
    filas = db.ejecutar_consulta(_SQL_LISTA) or []
    pendientes, ya_seguras, vacias = _clasificar(filas)

    print(f"Cuentas revisadas: {len(filas)}")
    print(f"Ya protegidas: {ya_seguras}")
    print(f"Sin contraseña: {vacias}")
    print(f"Pendientes de convertir: {len(pendientes)}")

    if not args.aplicar:
        print("Modo informativo. Usa --aplicar para escribir los cambios.")
        return 0

    if not pendientes:
        print("No hay contraseñas pendientes.")
        return 0

    def operacion(cursor):
        convertidas = 0
        for fila in pendientes:
            id_usuario = fila.get("id_usuario")
            valor = str(fila.get("pass_hash") or "")
            if id_usuario is None or not valor or es_hash(valor):
                continue
            cursor.execute(_SQL_UPDATE, (crear_hash(valor), id_usuario))
            convertidas += 1
        return convertidas

    convertidas = db.ejecutar_transaccion(operacion)
    if convertidas is None:
        print("No se pudo completar la migración; la transacción fue revertida.")
        return 1

    print(f"Contraseñas convertidas: {convertidas}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
