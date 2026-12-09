# -*- mode: python ; coding: utf-8 -*-

import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH).resolve().parent
PACKAGING = ROOT / "packaging"

datas = [(str(ROOT / "assets"), "assets")]
datas += collect_data_files("customtkinter")
datas += collect_data_files("reportlab")

# Solo se necesita el documento de descubrimiento de Drive v3. Incluir todo
# el caché de Google agregaría cientos de APIs que la aplicación no usa.
drive_doc = None
virtual_env = os.environ.get("VIRTUAL_ENV")
if virtual_env:
    drive_doc = (
        Path(virtual_env) / "Lib" / "site-packages" / "googleapiclient"
        / "discovery_cache" / "documents" / "drive.v3.json"
    )
if not drive_doc or not drive_doc.is_file():
    try:
        import googleapiclient

        drive_doc = (
            Path(googleapiclient.__file__).resolve().parent
            / "discovery_cache" / "documents" / "drive.v3.json"
        )
    except Exception:
        drive_doc = None
if drive_doc and drive_doc.is_file():
    datas.append(
        (str(drive_doc), "googleapiclient/discovery_cache/documents")
    )

# Paquete cifrado que permite que el .exe funcione sin configuración manual.
# La clave viaja en el propio ejecutable; no son archivos de texto plano.
paquete_portable = PACKAGING / "datos_portables.bin"
clave_portable = PACKAGING / "clave_portable.bin"
if not paquete_portable.is_file() or not clave_portable.is_file():
    raise SystemExit(
        "Falta el paquete portátil cifrado. Ejecuta primero "
        "scripts/generar_paquete_portable.py."
    )
datas.append((str(paquete_portable), "."))
datas.append((str(clave_portable), "."))

hiddenimports = [
    "psycopg_binary",
    "PIL._tkinter_finder",
    "googleapiclient.discovery",
    "googleapiclient.http",
    "google_auth_oauthlib.flow",
    "google.oauth2.credentials",
    "google.auth.transport.requests",
    "reportlab.pdfbase._fontdata",
    "reportlab.pdfbase.ttfonts",
    "cryptography.fernet",
]

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[str(PACKAGING / "runtime_hook.py")],
    excludes=["models.config"],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="CBTF_GestionAcademias",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "icono_ventana.ico"),
    version=str(PACKAGING / "version_info.txt"),
)
