from datetime import datetime
from tkinter import messagebox

from controllers.carga_asincrona import CargaAsincrona
from models.convocatoria_model import ConvocatoriaModel


class ConvocatoriasController:
    def __init__(self, view, es_admin=False):
        self.view = view
        self.model = ConvocatoriaModel()
        self.es_admin = bool(es_admin)
        self.id_convocatoria_edicion = None
        self._carga_after_id = None
        self._datos_cargados = False
        self._mostrando_alerta = False
        self._carga_async = CargaAsincrona(self.view)

        self.view.puede_eliminar = self.es_admin
        self.view.puede_editar = self.es_admin
        self.view.on_eliminar = self.eliminar_convocatoria
        self.view.on_editar = self.preparar_edicion
        self.view.on_cancelar_edicion = self.cancelar_edicion

        self.view.btn_guardar.configure(command=self.guardar_convocatoria)

    def _alerta(self, fn, titulo, mensaje):
        if self._mostrando_alerta:
            return None
        self._mostrando_alerta = True
        try:
            return fn(titulo, mensaje)
        finally:
            self._mostrando_alerta = False

    def cargar_convocatorias(self):
        self._datos_cargados = False
        self._carga_async.cancelar()
        if self._carga_after_id is not None:
            try:
                self.view.after_cancel(self._carga_after_id)
            except Exception:
                pass
            self._carga_after_id = None
        self.view.mostrar_cargando()
        self._carga_after_id = self.view.after(40, self._cargar_convocatorias_ahora)

    def _cargar_convocatorias_ahora(self):
        self._carga_after_id = None
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        self._carga_async.ejecutar(
            self.model.obtener_datos_lista,
            self._aplicar_convocatorias,
        )

    def _aplicar_convocatorias(self, ok, datos):
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        if ok:
            academias, lista_activas, lista_historia = datos
        else:
            print(f"--> No se pudieron cargar las convocatorias: {datos}")
            academias, lista_activas, lista_historia = [], [], []

        self.view.actualizar_opciones_academias(academias)
        self.view.mostrar_convocatorias(lista_activas, lista_historia)
        self._datos_cargados = True

    def _validar_formulario(self, datos):
        if not datos["orden"] or not datos["fecha"] or not datos["hora"]:
            self._alerta(
                messagebox.showwarning,
                "Campos vacíos",
                "Por favor completa la fecha, hora y el orden del día.",
            )
            return False

        try:
            datetime.strptime(f"{datos['fecha']} {datos['hora']}", "%Y-%m-%d %H:%M")
        except ValueError:
            self._alerta(
                messagebox.showwarning,
                "Formato inválido",
                "La fecha debe tener el formato AAAA-MM-DD y la hora HH:MM (24 horas).",
            )
            return False
        return True

    def guardar_convocatoria(self):
        if self._mostrando_alerta:
            return

        datos = self.view.obtener_datos_formulario()
        if not self._validar_formulario(datos):
            return

        id_academia = self.model.obtener_id_academia_por_nombre(datos["academia"])
        if not id_academia:
            self._alerta(
                messagebox.showwarning,
                "Academia no válida",
                "Selecciona una academia registrada antes de guardar la convocatoria.",
            )
            return

        timestamp_inicio = f"{datos['fecha']} {datos['hora']}:00"

        if self.id_convocatoria_edicion is not None:
            exito = self.model.actualizar_convocatoria(
                id_convocatoria=self.id_convocatoria_edicion,
                tipo_sesion=datos["tipo"],
                id_academia=id_academia,
                fecha_hora_inicio=timestamp_inicio,
                orden_dia=datos["orden"],
                documento_oficial=datos["doc_oficial"],
            )
            mensaje_exito = "La convocatoria se actualizó correctamente."
            titulo_exito = "Convocatoria actualizada"
            mensaje_error = "No se pudo actualizar la convocatoria en la base de datos."
        else:
            exito = self.model.crear_convocatoria(
                tipo_sesion=datos["tipo"],
                id_academia=id_academia,
                fecha_hora_inicio=timestamp_inicio,
                orden_dia=datos["orden"],
                documento_oficial=datos["doc_oficial"],
            )
            mensaje_exito = "¡Convocatoria emitida correctamente!"
            titulo_exito = "Éxito"
            mensaje_error = "No se pudo registrar la convocatoria en la base de datos."

        if exito:
            self._alerta(messagebox.showinfo, titulo_exito, mensaje_exito)
            self.id_convocatoria_edicion = None
            self.view.salir_modo_edicion()
            self.cargar_convocatorias()
            self.view.desplazar_lista_al_inicio()
        else:
            self._alerta(messagebox.showerror, "Error de guardado", mensaje_error)

    def preparar_edicion(self, convocatoria):
        if not self.es_admin:
            self._alerta(
                messagebox.showwarning,
                "Acceso restringido",
                "Solo el administrador puede editar convocatorias.",
            )
            return

        try:
            id_convocatoria = convocatoria["id_convocatoria"]
        except (KeyError, TypeError):
            self._alerta(
                messagebox.showerror,
                "Error",
                "No se pudieron obtener los datos de la convocatoria.",
            )
            return

        self.id_convocatoria_edicion = id_convocatoria
        self.view.cargar_datos_edicion(convocatoria)

    def cancelar_edicion(self):
        self.id_convocatoria_edicion = None
        self.view.salir_modo_edicion()

    def eliminar_convocatoria(self, id_convocatoria):
        if self._mostrando_alerta:
            return
        if not self.es_admin:
            self._alerta(
                messagebox.showwarning,
                "Acceso restringido",
                "Solo el administrador puede eliminar convocatorias.",
            )
            return

        confirmado = self._alerta(
            messagebox.askyesno,
            "Eliminar convocatoria",
            "¿Deseas eliminar esta convocatoria?\n\nEsta acción no se puede deshacer.",
        )
        if not confirmado:
            return

        if self.model.eliminar_convocatoria(id_convocatoria):
            if self.id_convocatoria_edicion == id_convocatoria:
                self.cancelar_edicion()
            self._alerta(
                messagebox.showinfo,
                "Convocatoria eliminada",
                "La convocatoria se eliminó correctamente.",
            )
            self.cargar_convocatorias()
        else:
            self._alerta(
                messagebox.showerror,
                "Error",
                "No se pudo eliminar la convocatoria (puede tener registros asociados). Revisa la consola para ver el detalle.",
            )