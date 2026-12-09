"""Diagnóstico del ejecutable: configuración, recursos, permisos y base de datos.

Se ejecuta con ``CBTF_GestionAcademias.exe --diagnostico``. No abre la
interfaz ni inicia sesión, así que no escribe en la base de datos. El informe
se guarda en la carpeta privada de datos para poder revisarlo aunque el
ejecutable se haya compilado sin consola.
"""

import json
import os
from datetime import datetime

from models.app_config import configuracion_db_completa, obtener_db_config
from models.rutas_app import (
    carpeta_archivos_materiales,
    carpeta_datos,
    es_frozen,
    ruta_config,
    ruta_diagnostico,
    ruta_google_credentials,
    ruta_google_token,
    ruta_log,
    ruta_recurso,
)


def _marcar(lineas, ok, etiqueta, detalle=""):
    estado = "OK" if ok else "FALLO"
    lineas.append(f"[{estado}] {etiqueta}" + (f": {detalle}" if detalle else ""))
    return ok


def _validar_json(ruta, claves_esperadas):
    try:
        with open(ruta, "r", encoding="utf-8") as archivo:
            datos = json.load(archivo)
        if not isinstance(datos, dict):
            return False
        return any(clave in datos for clave in claves_esperadas)
    except (OSError, ValueError):
        return False


def ejecutar_diagnostico():
    lineas = [
        "Diagnóstico de CBTF Gestión de Academias",
        f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Ejecutable empaquetado: {'sí' if es_frozen() else 'no'}",
        f"Carpeta de datos: {carpeta_datos()}",
        f"Archivo de configuración: {ruta_config()}",
        f"Archivo de registro: {ruta_log()}",
        "",
    ]

    todo_ok = True

    if es_frozen():
        paquete = ruta_recurso("datos_portables.bin")
        clave = ruta_recurso("clave_portable.bin")
        paquete_ok = paquete.is_file() and clave.is_file()
        todo_ok &= _marcar(
            lineas,
            paquete_ok,
            "Paquete portátil de configuración",
            "cifrado e incluido en el ejecutable"
            if paquete_ok
            else "no se encontró; el ejecutable está incompleto",
        )

    db = obtener_db_config()
    todo_ok &= _marcar(
        lineas,
        configuracion_db_completa(),
        "Configuración de PostgreSQL",
        "host, base, usuario y contraseña presentes"
        if configuracion_db_completa()
        else "faltan datos en config.json o variables de entorno",
    )
    if db.get("host"):
        lineas.append(f"  Servidor: {db.get('host')} / base: {db.get('dbname')}")
        lineas.append(f"  SSL: {db.get('sslmode')}")

    recursos = (
        ("assets/logo_CBTF.png", "Logo institucional"),
        ("assets/icono_ventana.ico", "Icono de Windows"),
        ("assets/entrada.jpeg", "Imagen de acceso"),
        ("assets/fonts/Inter-Regular.ttf", "Fuente Inter"),
        ("assets/icons/png", "Iconos Lucide"),
    )
    for relativa, etiqueta in recursos:
        ruta = ruta_recurso(relativa)
        todo_ok &= _marcar(lineas, ruta.exists(), f"Recurso {etiqueta}", str(ruta))

    try:
        prueba = carpeta_datos() / ".diagnostico_escritura"
        with open(prueba, "w", encoding="utf-8") as archivo:
            archivo.write("ok")
        prueba.unlink(missing_ok=True)
        todo_ok &= _marcar(lineas, True, "Escritura en la carpeta de datos")
    except OSError as error:
        todo_ok &= _marcar(lineas, False, "Escritura en la carpeta de datos", str(error))

    try:
        carpeta_materiales = carpeta_archivos_materiales()
        prueba = carpeta_materiales / ".diagnostico_escritura"
        with open(prueba, "w", encoding="utf-8") as archivo:
            archivo.write("ok")
        prueba.unlink(missing_ok=True)
        todo_ok &= _marcar(
            lineas, True, "Carpeta de materiales", str(carpeta_materiales)
        )
    except OSError as error:
        todo_ok &= _marcar(lineas, False, "Carpeta de materiales", str(error))

    credenciales = ruta_google_credentials()
    credenciales_ok = _validar_json(credenciales, ("installed", "web"))
    todo_ok &= _marcar(
        lineas,
        credenciales_ok,
        "Credenciales de Google",
        str(credenciales),
    )

    token = ruta_google_token()
    token_ok = token.is_file() and _validar_json(
        token, ("token", "refresh_token")
    )
    _marcar(
        lineas,
        token_ok,
        "Token de Google",
        str(token) if token_ok else "todavía no existe; se pedirá al usar Drive",
    )

    if configuracion_db_completa():
        try:
            from models.database_connection import Database_connection

            conexion = Database_connection()
            resultado = conexion.ejecutar_consulta("SELECT 1 AS ok;")
            Database_connection.cerrar_conexion_lectura()
            db_ok = bool(resultado and resultado[0].get("ok") == 1)
            todo_ok &= _marcar(
                lineas,
                db_ok,
                "Conexión con PostgreSQL",
                "SELECT 1 respondió correctamente"
                if db_ok
                else "sin respuesta del servidor",
            )
        except Exception as error:
            todo_ok &= _marcar(lineas, False, "Conexión con PostgreSQL", str(error))
    else:
        todo_ok &= _marcar(
            lineas, False, "Conexión con PostgreSQL", "sin configuración"
        )

    lineas.append("")
    lineas.append("RESULTADO: " + ("TODO OK" if todo_ok else "REVISAR LOS FALLOS"))
    texto = "\n".join(lineas) + "\n"

    try:
        ruta_diagnostico().write_text(texto, encoding="utf-8")
    except OSError:
        pass

    print(texto)
    return 0 if todo_ok else 1
