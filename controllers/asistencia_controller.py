from datetime import date, datetime
from tkinter import messagebox
from models.asistencia_model import AsistenciaModel


class AsistenciaController:
    def __init__(self, view):
        self.view = view
        self.model = AsistenciaModel()
        self._carga_after_id = None
        self._datos_cargados = False

        self.view.on_seleccionar_fecha = self._al_cambiar_fecha
        self.view.on_cambiar_filtro = self._al_cambiar_sesion_o_momento
        self.view.btn_guardar_asistencia.configure(command=self.guardar_asistencia)

        self.cargar_profesores()

    def _es_dia_pasado(self, fecha_str):
        try:
            f = datetime.strptime(fecha_str[:10], "%Y-%m-%d").date()
            return f < date.today()
        except Exception:
            return False

    def _al_cambiar_fecha(self, *_args):
        filtros = self.view.obtener_filtros_actuales()
        if not filtros:
            return
        self._cargar_lista_docentes(filtros, sincronizar_fecha_sesion=False)

    def _al_cambiar_sesion_o_momento(self, *_args):
        self.cargar_profesores()

    def cargar_profesores(self):
        convocatorias = self.model.obtener_convocatorias_vigentes()
        self.view.actualizar_sesiones_convocatorias(convocatorias)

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

        self._cargar_lista_docentes(filtros, sincronizar_fecha_sesion=True)
        self._datos_cargados = True

    def _cargar_lista_docentes(self, filtros, sincronizar_fecha_sesion=False):
        id_sesion = filtros.get("id_sesion")
        fechas_calendario = self.model.obtener_fechas_calendario(id_sesion)

        if sincronizar_fecha_sesion and filtros.get("fecha_sesion"):
            fechas_calendario = set(fechas_calendario) | {filtros["fecha_sesion"]}
            self.view.establecer_fecha_sin_disparar(filtros["fecha_sesion"])
            filtros = self.view.obtener_filtros_actuales() or filtros

        self.view.actualizar_fechas_habilitadas(fechas_calendario)

        fecha_str = filtros["fecha"]
        es_pasado = self._es_dia_pasado(fecha_str)

        if es_pasado:
            hubo_conv = self.model.existe_convocatoria_en_fecha(fecha_str)
            asistencias_dia = self.model.obtener_asistencias_dia(
                id_sesion=id_sesion,
                fecha=fecha_str,
                momento=filtros["momento"],
            )
            if not hubo_conv and not asistencias_dia:
                self.view.cargar_datos(
                    lista_profesores=[],
                    fecha=fecha_str,
                    momento=filtros["momento"],
                    mensaje_vacio="No hubo convocatoria para ese día.",
                    solo_lectura=True,
                )
                return

            profesores = self.model.obtener_docentes_con_asistencia(
                id_sesion=id_sesion,
                fecha=fecha_str,
                momento=filtros["momento"],
            )
            self.view.cargar_datos(
                lista_profesores=profesores,
                fecha=fecha_str,
                momento=filtros["momento"],
                solo_lectura=True,
            )
            return

        if not id_sesion:
            self.view.cargar_datos(
                lista_profesores=[],
                fecha=fecha_str,
                momento=filtros["momento"],
                mensaje_vacio="No hay convocatorias vigentes disponibles para pasar lista.",
                solo_lectura=True,
            )
            return

        profesores = self.model.obtener_docentes_con_asistencia(
            id_sesion=id_sesion,
            fecha=fecha_str,
            momento=filtros["momento"],
        )
        self.view.cargar_datos(
            lista_profesores=profesores,
            fecha=fecha_str,
            momento=filtros["momento"],
            solo_lectura=False,
        )

    def guardar_asistencia(self):
        datos = self.view.obtener_datos_para_guardar()

        if not datos or self._es_dia_pasado(datos.get("fecha", "")):
            messagebox.showinfo(
                "Solo consulta",
                "La asistencia de días anteriores no puede modificarse.",
            )
            return

        if not datos.get("id_sesion"):
            messagebox.showwarning(
                "Sin sesión activa",
                "Selecciona una convocatoria vigente antes de guardar la asistencia.",
            )
            return

        if not datos.get("registros"):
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
            self._al_cambiar_fecha()
        else:
            messagebox.showerror(
                "Error",
                "No se pudo guardar la asistencia en la base de datos. Revisa la consola para ver el detalle.",
            )