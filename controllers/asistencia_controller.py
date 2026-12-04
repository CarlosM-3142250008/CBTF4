from datetime import date, datetime
from tkinter import messagebox
from models.asistencia_model import AsistenciaModel


class AsistenciaController:
    def __init__(self, view):
        self.view = view
        self.model = AsistenciaModel()
        self._carga_after_id = None
        self._datos_cargados = False
        self._cache_fechas = {}
        self._fecha_elegida_manualmente = False
        self._ultima_sesion_id = None

        self.view.on_seleccionar_fecha = self._al_cambiar_fecha
        self.view.on_cambiar_sesion = self._al_cambiar_sesion
        self.view.on_cambiar_momento = self._al_cambiar_momento
        self.view.btn_guardar_asistencia.configure(command=self.guardar_asistencia)

    @staticmethod
    def _es_dia_pasado(fecha_str):
        try:
            f = datetime.strptime(fecha_str[:10], "%Y-%m-%d").date()
            return f < date.today()
        except Exception:
            return False

    def _obtener_fechas_con_cache(self, id_sesion, forzar=False):
        clave = id_sesion or "sin_sesion"
        if not forzar and clave in self._cache_fechas:
            return self._cache_fechas[clave]
        datos = self.model.obtener_fechas_calendario(id_sesion)
        self._cache_fechas[clave] = datos
        return datos

    def _al_cambiar_fecha(self, *_args):
        self._fecha_elegida_manualmente = True
        filtros = self.view.obtener_filtros_actuales()
        if not filtros:
            return
        self._cargar_lista_docentes(filtros, sincronizar_fecha_sesion=False)

    def _al_cambiar_sesion(self, *_args):
        self._fecha_elegida_manualmente = False
        self.cargar_profesores(sincronizar_fecha=True, forzar_fechas=True)

    def _al_cambiar_momento(self, *_args):
        filtros = self.view.obtener_filtros_actuales()
        if not filtros:
            return
        self._cargar_lista_docentes(filtros, sincronizar_fecha_sesion=False)

    def cargar_profesores(self, sincronizar_fecha=False, forzar_fechas=False):
        """Pinta el esqueleto y difiere las consultas al siguiente ciclo."""
        self._datos_cargados = False

        if self._carga_after_id is not None:
            try:
                self.view.after_cancel(self._carga_after_id)
            except Exception:
                pass
            self._carga_after_id = None

        self.view.mostrar_cargando()
        self._carga_after_id = self.view.after(
            30,
            lambda sync=sincronizar_fecha, ff=forzar_fechas: self._preparar_sesiones_y_cargar(
                sync, ff
            ),
        )

    def _preparar_sesiones_y_cargar(
        self, sincronizar_fecha=False, forzar_fechas=False
    ):
        self._carga_after_id = None
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        convocatorias = self.model.obtener_convocatorias_vigentes()
        self.view.actualizar_sesiones_convocatorias(convocatorias)

        filtros = self.view.obtener_filtros_actuales()
        if not filtros:
            return

        sesion_actual = filtros.get("id_sesion")
        cambio_sesion = sesion_actual != self._ultima_sesion_id
        self._ultima_sesion_id = sesion_actual

        debe_sincronizar = (
            sincronizar_fecha or cambio_sesion
        ) and not self._fecha_elegida_manualmente

        self._cargar_profesores_ahora(
            filtros,
            sincronizar_fecha_sesion=debe_sincronizar,
            forzar_fechas=forzar_fechas,
        )

    def _cargar_profesores_ahora(
        self, filtros, sincronizar_fecha_sesion=False, forzar_fechas=False
    ):
        self._carga_after_id = None
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        self._cargar_lista_docentes(
            filtros,
            sincronizar_fecha_sesion=sincronizar_fecha_sesion,
            forzar_fechas=forzar_fechas,
        )
        self._datos_cargados = True

    def _cargar_lista_docentes(
        self, filtros, sincronizar_fecha_sesion=False, forzar_fechas=False
    ):
        id_sesion = filtros.get("id_sesion")
        info_fechas = self._obtener_fechas_con_cache(id_sesion, forzar=forzar_fechas)
        fechas_academia = set(info_fechas.get("academia") or set())
        fechas_habilitadas = set(info_fechas.get("todas") or set())

        if (
            sincronizar_fecha_sesion
            and not self._fecha_elegida_manualmente
            and filtros.get("fecha_sesion")
        ):
            fecha_ses = filtros["fecha_sesion"]
            fechas_academia.add(fecha_ses)
            fechas_habilitadas.add(fecha_ses)
            self.view.establecer_fecha_sin_disparar(fecha_ses)
            filtros = self.view.obtener_filtros_actuales() or filtros

        self.view.actualizar_fechas_habilitadas(
            fechas_habilitadas,
            fechas_academia=fechas_academia,
        )

        fecha_str = filtros["fecha"]
        momento = filtros["momento"]
        es_pasado = self._es_dia_pasado(fecha_str)

        if es_pasado:
            hubo_conv = self.model.existe_convocatoria_en_fecha(fecha_str, id_sesion)
            asistencias_dia = self.model.obtener_asistencias_dia(
                id_sesion=id_sesion,
                fecha=fecha_str,
                momento=momento,
            )
            if not hubo_conv and not asistencias_dia:
                self.view.cargar_datos(
                    lista_profesores=[],
                    fecha=fecha_str,
                    momento=momento,
                    mensaje_vacio="No hubo convocatoria para ese día.",
                    solo_lectura=True,
                )
                return

            profesores = self.model.obtener_docentes_con_asistencia(
                id_sesion=id_sesion,
                fecha=fecha_str,
                momento=momento,
            )
            self.view.cargar_datos(
                lista_profesores=profesores,
                fecha=fecha_str,
                momento=momento,
                solo_lectura=True,
            )
            return

        if not id_sesion:
            self.view.cargar_datos(
                lista_profesores=[],
                fecha=fecha_str,
                momento=momento,
                mensaje_vacio="No hay convocatorias vigentes disponibles para pasar lista.",
                solo_lectura=True,
            )
            return

        profesores = self.model.obtener_docentes_con_asistencia(
            id_sesion=id_sesion,
            fecha=fecha_str,
            momento=momento,
        )
        self.view.cargar_datos(
            lista_profesores=profesores,
            fecha=fecha_str,
            momento=momento,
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
            self._obtener_fechas_con_cache(datos["id_sesion"], forzar=True)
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