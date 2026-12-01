from tkinter import messagebox
from models.asistencia_model import AsistenciaModel


class AsistenciaController:
    def __init__(self, view):
        self.view = view
        self.model = AsistenciaModel()
        self._carga_after_id = None
        self._datos_cargados = False

        self.view.on_seleccionar_fecha = self._al_cambiar_filtro_o_fecha
        self.view.on_cambiar_filtro = self._al_cambiar_filtro_o_fecha
        self.view.btn_guardar_asistencia.configure(command=self.guardar_asistencia)

        # Carga inicial del tablero y de la lista del día actual
        self.cargar_profesores()

    def _al_cambiar_filtro_o_fecha(self, *_args):
        self.cargar_profesores()

    def cargar_profesores(self):
        filtros = self.view.obtener_filtros_actuales()
        if not filtros:
            return

        self._datos_cargados = False

        if self._carga_after_id is not None:
            try:
                self.view.after_cancel(self._carga_after_id)
            except Exception:
                pass

        self.view.mostrar_cargando()
        self._carga_after_id = self.view.after(
            35,
            lambda f=filtros: self._cargar_profesores_ahora(f),
        )

    def _cargar_profesores_ahora(self, filtros):
        self._carga_after_id = None
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        fechas_reunion = self.model.obtener_fechas_reuniones(filtros["id_sesion"])
        self.view.actualizar_fechas_habilitadas(fechas_reunion)

        profesores = self.model.obtener_docentes_con_asistencia(
            id_sesion=filtros["id_sesion"],
            fecha=filtros["fecha"],
            momento=filtros["momento"],
        )
        self.view.cargar_datos(
            lista_profesores=profesores,
            fecha=filtros["fecha"],
            momento=filtros["momento"],
        )
        self._datos_cargados = True

    def guardar_asistencia(self):
        datos = self.view.obtener_datos_para_guardar()

        if not datos or not datos.get("registros"):
            messagebox.showwarning(
                "Atención",
                "No hay docentes en la lista para registrar asistencia.",
            )
            return

        guardados = self.model.guardar_asistencias(
            registros=datos["registros"],
            id_sesion=datos["id_sesion"],
            fecha=datos["fecha"],
            momento=datos["momento"],
        )

        if guardados > 0:
            messagebox.showinfo(
                "Éxito",
                f"Se guardó la asistencia del {datos['fecha']} ({guardados} docentes).",
            )
            self.cargar_profesores()
        else:
            messagebox.showerror(
                "Error",
                "No se pudo guardar la asistencia en la base de datos. Revisa la consola para ver el detalle.",
            )