import os
import re
import sys
import tempfile
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from models.app_config import obtener_drive_config
from models.rutas_app import (
    carpeta_datos,
    ruta_google_credentials,
    ruta_google_token,
)

SCOPES = ["https://www.googleapis.com/auth/drive"]


BASE_DIR = str(carpeta_datos())
CREDENTIALS_FILE = str(ruta_google_credentials())
TOKEN_PATH = str(ruta_google_token())
CARPETA_RAIZ_ID = str(
    obtener_drive_config().get("carpeta_raiz_id")
    or "18o8xOYT658ZUJJVI9KpkIoSLJgCKBYjm"
)


class DriveService:
    def __init__(self):
        self.service = self.authenticar()

    def authenticar(self):
        creds = None
        if os.path.exists(TOKEN_PATH):
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(CREDENTIALS_FILE):
                    raise FileNotFoundError(
                        "No se encontró el archivo de credenciales de Google. "
                        "Colócalo en la carpeta de datos de CBTF."
                    )
                flow = InstalledAppFlow.from_client_secrets_file(
                    CREDENTIALS_FILE, SCOPES
                )
                creds = flow.run_local_server(port=0)
            carpeta_datos().mkdir(parents=True, exist_ok=True)
            descriptor, ruta_temp = tempfile.mkstemp(
                prefix="token_", suffix=".json", dir=str(carpeta_datos())
            )
            try:
                with os.fdopen(descriptor, "w", encoding="utf-8") as token:
                    token.write(creds.to_json())
                try:
                    os.chmod(ruta_temp, 0o600)
                except OSError:
                    pass
                os.replace(ruta_temp, TOKEN_PATH)
            finally:
                if os.path.exists(ruta_temp):
                    try:
                        os.remove(ruta_temp)
                    except OSError:
                        pass

        return build("drive", "v3", credentials=creds)

    def obtener_o_crear_subcarpeta(self, nombre_carpeta):
        if not nombre_carpeta:
            return CARPETA_RAIZ_ID

        nombre_limpio = nombre_carpeta.replace("'", "\\'").strip()
        query = (
            f"name = '{nombre_limpio}' and "
            f"'{CARPETA_RAIZ_ID}' in parents and "
            f"mimeType = 'application/vnd.google-apps.folder' and "
            f"trashed = false"
        )
        resultados = (
            self.service.files()
            .list(
                q=query,
                spaces="drive",
                fields="files(id, name)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            )
            .execute()
        )
        archivos = resultados.get("files", [])

        if archivos:
            return archivos[0]["id"]

        metadata_carpeta = {
            "name": nombre_carpeta.strip(),
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [CARPETA_RAIZ_ID],
        }
        carpeta = (
            self.service.files()
            .create(
                body=metadata_carpeta,
                fields="id",
                supportsAllDrives=True,
            )
            .execute()
        )
        return carpeta.get("id")

    @staticmethod
    def _escapar_consulta(nombre):
        return str(nombre).replace("\\", "\\\\").replace("'", "\\'")

    def buscar_archivo(self, nombre_archivo, nombre_academia=None):
        """Busca un archivo por nombre dentro de la carpeta destino.

        Devuelve el primer archivo encontrado o ``None``. Se usa para no
        volver a subir un reporte que ya existe en Drive, incluso si la
        aplicación se cerró antes de guardar su registro local.
        """
        if not nombre_archivo:
            return None

        try:
            carpeta_destino_id = self.obtener_o_crear_subcarpeta(nombre_academia)
            nombre_limpio = self._escapar_consulta(nombre_archivo)
            query = (
                f"name = '{nombre_limpio}' and "
                f"'{carpeta_destino_id}' in parents and "
                f"trashed = false"
            )
            resultados = (
                self.service.files()
                .list(
                    q=query,
                    spaces="drive",
                    fields="files(id, name, webViewLink)",
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True,
                )
                .execute()
            )
            archivos = resultados.get("files", [])
            return archivos[0] if archivos else None
        except Exception as e:
            print(f"--> Error al buscar el archivo en Google Drive: {e}")
            return None

    def subir_archivo(
        self,
        ruta_local,
        nombre_academia=None,
        nombre_remoto=None,
        reutilizar_si_existe=False,
        publico=True,
    ):
        if not os.path.exists(ruta_local):
            return None

        try:
            carpeta_destino_id = self.obtener_o_crear_subcarpeta(nombre_academia)
            nombre_archivo = os.path.basename(nombre_remoto or ruta_local)

            if reutilizar_si_existe:
                existente = self.buscar_archivo(nombre_archivo, nombre_academia)
                if existente:
                    enlace = existente.get("webViewLink")
                    if not enlace and existente.get("id"):
                        enlace = (
                            "https://drive.google.com/file/d/"
                            f"{existente['id']}/view"
                        )
                    if enlace:
                        return enlace

            metadata = {
                "name": nombre_archivo,
                "parents": [carpeta_destino_id],
            }
            media = MediaFileUpload(ruta_local, resumable=True)

            archivo = (
                self.service.files()
                .create(
                    body=metadata,
                    media_body=media,
                    fields="id, webViewLink",
                    supportsAllDrives=True,
                )
                .execute()
            )

            file_id = archivo.get("id")
            if file_id and publico:
                try:
                    self.service.permissions().create(
                        fileId=file_id,
                        body={"type": "anyone", "role": "reader"},
                        supportsAllDrives=True,
                    ).execute()
                except Exception as perm_err:
                    print(f"--> Aviso al asignar permiso público en Drive: {perm_err}")

            return archivo.get("webViewLink")

        except Exception as e:
            print(f"--> Error al subir archivo a Google Drive: {e}")
            return None

    def eliminar_archivo(self, enlace_drive):
        if not enlace_drive or "drive.google.com" not in enlace_drive:
            return

        match = re.search(r"/d/([a-zA-Z0-9_-]+)", enlace_drive)
        if not match:
            return

        file_id = match.group(1)
        try:
            self.service.files().delete(
                fileId=file_id, supportsAllDrives=True
            ).execute()
        except Exception as e:
            print(f"--> No se pudo eliminar el archivo en Google Drive ({file_id}): {e}")