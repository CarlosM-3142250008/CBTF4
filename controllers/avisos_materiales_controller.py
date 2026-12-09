import os
import shutil
from datetime import datetime
from tkinter import messagebox

from controllers.carga_asincrona import CargaAsincrona
from models.avisos_materiales_model import AvisosMaterialesModel
from models.convocatoria_model import ConvocatoriaModel
from models.rutas_app import carpeta_archivos_materiales
from views.dialogos import confirmar_eliminacion
from views.ui_utils import parse_fecha

CARPETA_ARCHIVOS = str(carpeta_archivos_materiales())

MAX_NOMBRE_MATERIAL = 120
MAX_DESCRIPCION_MATERIAL = 500
MAX_TAMANO_ARCHIVO_MB = 50
MAX_TAMANO_ARCHIVO_BYTES = MAX_TAMANO_ARCHIVO_MB * 1024 * 1024


class AvisosMaterialesController:
    def __init__(self, view, id_usuario=1, es_admin=False):
        self.view = view
        self.id_usuario = id_usuario
        self.es_admin = bool(es_admin)
        self.model = AvisosMaterialesModel()
        self.conv_model = ConvocatoriaModel()
        self.drive = None
        self.mapa_academias = {}

        self.aviso_en_edicion = None
        self.material_en_edicion = None
        self._carga_after_id = None
        self._datos_cargados = False
        self._carga_async = CargaAsincrona(self.view)
        self._eliminacion_en_curso = False
        self._guardando_aviso = False
        self._guardando_material = False

        self.view.puede_eliminar = self.es_admin
        self.view.puede_editar = self.es_admin
        self.view.on_eliminar_aviso = self.eliminar_aviso
        self.view.on_eliminar_material = self.eliminar_material
        self.view.on_editar_aviso = self.preparar_edicion_aviso
        self.view.on_editar_material = self.preparar_edicion_material
        self.view.on_cancelar_edicion_aviso = self.cancelar_edicion_aviso
        self.view.on_cancelar_edicion_material = self.cancelar_edicion_material

        self.view.habilitar_carga_archivos(self.es_admin)
        self.view.btn_guardar_aviso.configure(command=self.guardar_aviso)
        self.view.btn_guardar_material.configure(command=self.guardar_material)

    def cargar_datos(self):
        self._datos_cargados = False
        self._carga_async.cancelar()
        if self._carga_after_id is not None:
            try:
                self.view.after_cancel(self._carga_after_id)
            except Exception:
                pass
        self.view.mostrar_cargando()
        self._carga_after_id = self.view.after(40, self._cargar_datos_ahora)

    def _cargar_datos_ahora(self):
        self._carga_after_id = None
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        self._carga_async.ejecutar(
            self.model.obtener_datos_completos,
            self._aplicar_datos,
        )

    def _aplicar_datos(self, ok, datos):
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        if ok:
            academias, avisos, materiales = datos
        else:
            print(f"--> No se pudieron cargar avisos y materiales: {datos}")
            academias, avisos, materiales = [], [], []

        self.mapa_academias = {
            a['nombre_academia']: a['id_academia'] for a in (academias or [])
        }
        self.view.actualizar_academias_dinamicas(list(self.mapa_academias.keys()))
        self.view.mostrar_avisos(avisos)
        self.view.mostrar_materiales(materiales)
        self._datos_cargados = True

    def guardar_aviso(self):
        if self._guardando_aviso:
            return
        self._guardando_aviso = True
        try:
            self.view.btn_guardar_aviso.configure(state="disabled")
            self._procesar_guardado_aviso()
        finally:
            self._guardando_aviso = False
            try:
                if self.view.winfo_exists():
                    self.view.btn_guardar_aviso.configure(state="normal")
            except Exception:
                pass

    def _procesar_guardado_aviso(self):
        datos = self.view.obtener_datos_avisos()
        if not datos['titulo'] or not datos['emisor'] or not datos['detalle']:
            messagebox.showwarning("Campos vacíos", "Por favor completa los campos del aviso.")
            return

        fecha_evento = parse_fecha(datos.get('fecha_evento'))
        if not fecha_evento:
            messagebox.showwarning(
                "Fecha inválida",
                "La fecha del evento debe tener el formato AAAA-MM-DD."
            )
            return

        id_destinatario = self.mapa_academias.get(datos['destinatario'])

        if self.aviso_en_edicion is not None:
            exito = self.model.actualizar_aviso(
                id_aviso=self.aviso_en_edicion['id_aviso'],
                titulo=datos['titulo'],
                emisor=datos['emisor'],
                fecha_evento=fecha_evento.date(),
                contenido=datos['detalle'],
                id_academia_destinatario=id_destinatario,
                destinatario_texto=datos['destinatario']
            )
            titulo_exito = "Aviso actualizado"
            mensaje_exito = "El aviso se actualizó correctamente."
            mensaje_error = "No se pudo actualizar el aviso. Revisa la consola para ver el detalle."
        else:
            exito = self.model.crear_aviso(
                datos['titulo'],
                datos['emisor'],
                fecha_evento.strftime("%Y-%m-%d"),
                datos['detalle'],
                id_usuario=self.id_usuario,
                id_academia_destinatario=id_destinatario,
                destinatario_texto=datos['destinatario']
            )
            titulo_exito = "Éxito"
            mensaje_exito = "Aviso publicado correctamente."
            mensaje_error = "No se pudo publicar el aviso. Revisa la consola para ver el detalle."

        if exito:
            messagebox.showinfo(titulo_exito, mensaje_exito)
            self.aviso_en_edicion = None
            self.view.salir_modo_edicion_aviso()
            self.cargar_datos()
            self.view.ir_a_avisos()
        else:
            messagebox.showerror("Error", mensaje_error)

    def preparar_edicion_aviso(self, aviso):
        if not self.es_admin:
            messagebox.showwarning(
                "Acceso restringido",
                "Solo el administrador puede editar avisos."
            )
            return

        if not isinstance(aviso, dict) or 'id_aviso' not in aviso:
            messagebox.showerror("Error", "No se pudieron obtener los datos del aviso.")
            return

        self.aviso_en_edicion = dict(aviso)
        self.view.cargar_datos_edicion_aviso(aviso)

    def cancelar_edicion_aviso(self):
        self.aviso_en_edicion = None
        self.view.salir_modo_edicion_aviso()

    @staticmethod
    def _normalizar_texto(texto):
        return " ".join(str(texto or "").split())

    def _validar_datos_material(self, datos):
        if not isinstance(datos, dict):
            return False, "No se pudieron leer los datos del material."

        nombre = self._normalizar_texto(datos.get("nombre"))
        if not nombre:
            return False, "El nombre del material es obligatorio."
        if len(nombre) < 2:
            return False, "El nombre del material debe tener al menos 2 caracteres."
        if len(nombre) > MAX_NOMBRE_MATERIAL:
            return False, f"El nombre del material no puede exceder {MAX_NOMBRE_MATERIAL} caracteres."

        categoria = str(datos.get("categoria") or "").strip()
        if not categoria:
            return False, "Selecciona una categoría o academia para el material."

        descripcion = self._normalizar_texto(datos.get("descripcion"))
        if len(descripcion) > MAX_DESCRIPCION_MATERIAL:
            return (
                False,
                f"La descripción no puede exceder {MAX_DESCRIPCION_MATERIAL} caracteres.",
            )

        return True, {
            "nombre": nombre,
            "categoria": categoria,
            "descripcion": descripcion,
        }

    @staticmethod
    def _validar_archivo_individual(ruta):
        if not ruta or not isinstance(ruta, str):
            return False, "Ruta de archivo no válida."

        ruta_abs = os.path.abspath(ruta)
        if not os.path.exists(ruta_abs):
            return False, "El archivo ya no existe en la ruta seleccionada."
        if not os.path.isfile(ruta_abs):
            return False, "La ruta seleccionada no corresponde a un archivo."

        try:
            tamano = os.path.getsize(ruta_abs)
        except OSError as e:
            return False, f"No se pudo leer el archivo ({e})."

        if tamano <= 0:
            return False, "El archivo está vacío (0 bytes)."
        if tamano > MAX_TAMANO_ARCHIVO_BYTES:
            return False, f"Supera el límite de {MAX_TAMANO_ARCHIVO_MB} MB."

        return True, ruta_abs

    def _validar_lista_archivos(self, rutas):
        validos = []
        errores = []
        vistos = set()

        for ruta in rutas or []:
            ok, resultado = self._validar_archivo_individual(ruta)
            if not ok:
                errores.append(f"{os.path.basename(str(ruta) or 'archivo')}: {resultado}")
                continue

            clave = os.path.normcase(resultado)
            if clave in vistos:
                continue
            vistos.add(clave)
            validos.append(resultado)

        return validos, errores

    def _subir_archivo_a_drive(self, ruta_local, categoria):
        drive = self._obtener_drive()
        if drive is None:
            return None, "No se pudo inicializar el servicio de Google Drive."
        enlace = drive.subir_archivo(ruta_local, nombre_academia=categoria)
        if not enlace:
            return None, "Google Drive no devolvió un enlace válido."
        return enlace, None

    def guardar_material(self):
        if self._guardando_material:
            return
        self._guardando_material = True
        try:
            self.view.establecer_estado_materiales(ocupado=True)
            self._procesar_guardado_material()
        finally:
            self._guardando_material = False
            try:
                if self.view.winfo_exists():
                    self.view.establecer_estado_materiales(ocupado=False)
            except Exception:
                pass

    def _procesar_guardado_material(self):
        if not self.es_admin:
            messagebox.showwarning(
                "Acceso restringido",
                "Solo el administrador puede guardar o editar materiales."
            )
            return

        datos = self.view.obtener_datos_materiales()
        valido, res_datos = self._validar_datos_material(datos)
        if not valido:
            messagebox.showwarning("Validación de material", res_datos)
            return

        archivos_crudos = self.view.obtener_archivos_seleccionados()
        archivos_validos, errores_archivo = self._validar_lista_archivos(archivos_crudos)

        if errores_archivo:
            messagebox.showwarning(
                "Archivos no válidos",
                "Revisa los siguientes archivos antes de guardar:\n\n"
                + "\n".join(errores_archivo[:5]),
            )
            return

        nombre = res_datos["nombre"]
        categoria = res_datos["categoria"]
        descripcion = res_datos["descripcion"]
        id_destinatario = self.mapa_academias.get(categoria)

        if self.material_en_edicion is not None:
            id_material = self.material_en_edicion.get("id_material")
            if id_material is None:
                messagebox.showerror("Error", "No se identificó el material a editar.")
                return

            enlace_anterior = self.material_en_edicion.get("enlace")
            enlace_final = enlace_anterior
            nuevo_enlace_subido = None

            if archivos_validos:
                enlace_principal, err_drive = self._subir_archivo_a_drive(
                    archivos_validos[0], categoria
                )
                if not enlace_principal:
                    messagebox.showerror(
                        "Error al subir archivo",
                        f"No se pudo subir '{os.path.basename(archivos_validos[0])}': {err_drive}",
                    )
                    return
                enlace_final = enlace_principal
                nuevo_enlace_subido = enlace_principal

            descripcion_final = descripcion or (
                self.material_en_edicion.get("descripcion") or ""
            )

            exito = self.model.actualizar_material(
                id_material=id_material,
                nombre=nombre,
                id_catalogo=self.material_en_edicion.get("id_catalogo", 1),
                descripcion=descripcion_final,
                enlace=enlace_final,
                id_academia_destinatario=id_destinatario,
            )

            if not exito:
                if nuevo_enlace_subido:
                    self._limpiar_recurso_remoto_o_local(nuevo_enlace_subido)
                messagebox.showerror(
                    "Error",
                    "No se pudo actualizar el material en la base de datos.",
                )
                return

            if nuevo_enlace_subido and enlace_anterior and enlace_anterior != nuevo_enlace_subido:
                self._limpiar_recurso_remoto_o_local(enlace_anterior)

            extras_creados = 0
            if len(archivos_validos) > 1:
                extras_preparados = []
                for ruta_extra in archivos_validos[1:]:
                    enlace_extra, err_extra = self._subir_archivo_a_drive(
                        ruta_extra, categoria
                    )
                    if enlace_extra:
                        nombre_base = os.path.splitext(os.path.basename(ruta_extra))[0]
                        extras_preparados.append((
                            f"{nombre} - {nombre_base}",
                            descripcion_final or "Material disponible en Google Drive.",
                            enlace_extra,
                        ))
                    else:
                        errores_archivo.append(
                            f"{os.path.basename(ruta_extra)}: {err_extra}"
                        )
                if extras_preparados:
                    extras_creados = self.model.crear_materiales(
                        extras_preparados,
                        id_usuario=self.id_usuario,
                        id_academia_destinatario=id_destinatario,
                        id_catalogo=self.material_en_edicion.get("id_catalogo", 1),
                    )

            mensaje = "El material se actualizó correctamente."
            if extras_creados:
                mensaje += f"\nTambién se añadieron {extras_creados} archivo(s) adicional(es)."
            if errores_archivo:
                mensaje += "\n\nAlgunos archivos adicionales no se subieron:\n" + "\n".join(
                    errores_archivo[:5]
                )

            messagebox.showinfo("Material actualizado", mensaje)
            self.material_en_edicion = None
            self.view.salir_modo_edicion_material()
            self.cargar_datos()
            self.view.ir_a_materiales()
            return

        if not archivos_validos:
            exito = self.model.crear_material(
                nombre=nombre,
                id_catalogo=1,
                descripcion=descripcion,
                enlace=None,
                id_usuario=self.id_usuario,
                id_academia_destinatario=id_destinatario,
            )
            if exito:
                messagebox.showinfo(
                    "Éxito",
                    "Material guardado correctamente.",
                )
                self.view.salir_modo_edicion_material()
                self.cargar_datos()
                self.view.ir_a_materiales()
            else:
                messagebox.showerror(
                    "Error",
                    "No se pudo guardar el material en la base de datos.",
                )
            return

        preparados = []
        errores_subida = []
        for idx, ruta in enumerate(archivos_validos, start=1):
            enlace_drive, err_drive = self._subir_archivo_a_drive(ruta, categoria)
            if not enlace_drive:
                errores_subida.append(f"{os.path.basename(ruta)}: {err_drive}")
                continue

            if len(archivos_validos) == 1:
                titulo_material = nombre
            else:
                nombre_sin_ext = os.path.splitext(os.path.basename(ruta))[0]
                titulo_material = f"{nombre} ({idx}: {nombre_sin_ext})"[:MAX_NOMBRE_MATERIAL]

            desc_material = descripcion or "Material disponible en Google Drive."
            preparados.append((titulo_material, desc_material, enlace_drive))

        if not preparados:
            detalle = "\n".join(errores_subida[:5]) if errores_subida else "Error desconocido."
            messagebox.showerror(
                "Error al subir",
                "No se pudo subir ningún archivo a Google Drive.\n\n" + detalle,
            )
            return

        insertados = self.model.crear_materiales(
            preparados,
            id_usuario=self.id_usuario,
            id_academia_destinatario=id_destinatario,
        )

        if insertados != len(preparados):
            for _, _, enlace_subido in preparados:
                self._limpiar_recurso_remoto_o_local(enlace_subido)
            messagebox.showerror(
                "Error",
                "No se pudieron registrar los materiales en la base de datos.",
            )
            return

        mensaje = (
            f"Se guardó el material con {insertados} archivo"
            f"{'s' if insertados != 1 else ''} correctamente."
        )
        if errores_subida:
            mensaje += "\n\nNo se pudieron subir:\n" + "\n".join(errores_subida[:5])

        messagebox.showinfo("Material guardado", mensaje)
        self.view.salir_modo_edicion_material()
        self.cargar_datos()
        self.view.ir_a_materiales()

    def subir_archivos(self):
        self.guardar_material()

    def preparar_edicion_material(self, material):
        if not self.es_admin:
            messagebox.showwarning(
                "Acceso restringido",
                "Solo el administrador puede editar materiales."
            )
            return

        if not isinstance(material, dict) or 'id_material' not in material:
            messagebox.showerror("Error", "No se pudieron obtener los datos del material.")
            return

        self.material_en_edicion = dict(material)
        self.view.cargar_datos_edicion_material(material)

    def cancelar_edicion_material(self):
        self.material_en_edicion = None
        self.view.salir_modo_edicion_material()

    def _obtener_drive(self):
        if self.drive is None:
            from models.drive_service import DriveService

            try:
                self.drive = DriveService()
            except Exception as error:
                print(f"--> No se pudo inicializar Google Drive: {error}")
                return None
        return self.drive

    def _limpiar_recurso_remoto_o_local(self, enlace):
        if not enlace:
            return
        if 'drive.google.com' in enlace:
            try:
                self._obtener_drive().eliminar_archivo(enlace)
            except Exception as e:
                print(f"--> Error al limpiar archivo en Drive: {e}")
        else:
            self._borrar_archivo_subido(enlace)

    def _copiar_archivo(self, ruta_origen):
        os.makedirs(CARPETA_ARCHIVOS, exist_ok=True)

        nombre_original = os.path.basename(ruta_origen)
        tallo, extension = os.path.splitext(nombre_original)
        tallo_seguro = "".join(
            caracter for caracter in tallo if caracter not in '<>:"/\\|?*'
        ).strip() or "archivo"
        tallo_seguro = tallo_seguro[:80]

        marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        base = f"{marca}_{tallo_seguro}"
        destino = os.path.join(CARPETA_ARCHIVOS, f"{base}{extension}")
        contador = 1
        while os.path.exists(destino):
            destino = os.path.join(CARPETA_ARCHIVOS, f"{base}_{contador}{extension}")
            contador += 1

        shutil.copy2(ruta_origen, destino)
        return destino

    @staticmethod
    def _esta_en_carpeta_archivos(ruta):
        try:
            ruta_abs = os.path.abspath(ruta)
            carpeta_abs = os.path.abspath(CARPETA_ARCHIVOS)
            return os.path.commonpath([ruta_abs, carpeta_abs]) == carpeta_abs
        except (TypeError, ValueError):
            return False

    def _borrar_archivo_subido(self, ruta):
        if not ruta or not self._esta_en_carpeta_archivos(ruta):
            return
        try:
            if os.path.isfile(ruta):
                os.remove(ruta)
        except OSError as e:
            print(f"--> No se pudo borrar el archivo {ruta}: {e}")

    def _alerta(self, tipo, titulo, mensaje):
        try:
            parent = self.view.winfo_toplevel()
        except Exception:
            parent = None
        if parent is None:
            return tipo(titulo, mensaje)
        return tipo(titulo, mensaje, parent=parent)

    def eliminar_aviso(self, id_aviso):
        if self._eliminacion_en_curso:
            return
        self._eliminacion_en_curso = True
        try:
            if not self.es_admin:
                self._alerta(
                    messagebox.showwarning,
                    "Acceso restringido",
                    "Solo el administrador puede eliminar avisos.",
                )
                return

            if id_aviso is None:
                self._alerta(
                    messagebox.showwarning,
                    "Aviso no válido",
                    "No se pudo identificar el aviso a eliminar.",
                )
                return

            if not confirmar_eliminacion(
                self.view,
                "Eliminar aviso",
                "¿Deseas eliminar este aviso?\n\nEsta acción no se puede deshacer.",
            ):
                return

            if self.model.eliminar_aviso(id_aviso):
                if self.aviso_en_edicion and self.aviso_en_edicion.get('id_aviso') == id_aviso:
                    self.cancelar_edicion_aviso()
                self._alerta(
                    messagebox.showinfo,
                    "Aviso eliminado",
                    "El aviso se eliminó correctamente.",
                )
                self.cargar_datos()
            else:
                self._alerta(
                    messagebox.showerror,
                    "Error",
                    "No se pudo eliminar el aviso. Revisa la consola para ver el detalle.",
                )
        finally:
            self._eliminacion_en_curso = False

    def eliminar_material(self, id_material):
        if self._eliminacion_en_curso:
            return
        self._eliminacion_en_curso = True
        try:
            if not self.es_admin:
                self._alerta(
                    messagebox.showwarning,
                    "Acceso restringido",
                    "Solo el administrador puede eliminar materiales.",
                )
                return

            if id_material is None:
                self._alerta(
                    messagebox.showwarning,
                    "Material no válido",
                    "No se pudo identificar el material a eliminar.",
                )
                return

            if not confirmar_eliminacion(
                self.view,
                "Eliminar material",
                "¿Deseas eliminar este material?\n\nEsta acción no se puede deshacer.",
            ):
                return

            material = self.model.obtener_material(id_material)

            if self.model.eliminar_material(id_material):
                if self.material_en_edicion and self.material_en_edicion.get('id_material') == id_material:
                    self.cancelar_edicion_material()
                if material:
                    self._limpiar_recurso_remoto_o_local(material.get('enlace'))
                self._alerta(
                    messagebox.showinfo,
                    "Material eliminado",
                    "El material se eliminó correctamente.",
                )
                self.cargar_datos()
            else:
                self._alerta(
                    messagebox.showerror,
                    "Error",
                    "No se pudo eliminar el material. Revisa la consola para ver el detalle.",
                )
        finally:
            self._eliminacion_en_curso = False