import os
import webbrowser
from datetime import date, datetime
from tkinter import messagebox
from models.asistencia_model import AsistenciaModel

MOMENTOS_REQUERIDOS = (
    "Inicio de Sesión",
    "Mitad de Sesión",
    "Final de Sesión",
)


class AsistenciaController:
    def __init__(self, view):
        self.view = view
        self.model = AsistenciaModel()
        self._carga_after_id = None
        self._datos_cargados = False
        self._cache_fechas = {}
        self._fecha_elegida_manualmente = False
        self._ultima_sesion_id = None
        self._guardando = False
        self._generando_reporte = False
        # El historial se carga desde la base para que el estado de los
        # reportes sobreviva al cierre y reapertura de la aplicación.
        self._reportes_subidos = self._cargar_reportes_subidos()

        self.view.on_seleccionar_fecha = self._al_cambiar_fecha
        self.view.on_cambiar_sesion = self._al_cambiar_sesion
        self.view.on_cambiar_momento = self._al_cambiar_momento
        self.view.btn_guardar_asistencia.configure(command=self.guardar_asistencia)

        if hasattr(self.view, "btn_generar_reporte"):
            self.view.btn_generar_reporte.configure(command=self.generar_reporte_drive)

        self.cargar_profesores(sincronizar_fecha=True, forzar_fechas=True)

    @staticmethod
    def _parsear_fecha(fecha_str):
        if not fecha_str:
            return None
        try:
            return datetime.strptime(str(fecha_str)[:10], "%Y-%m-%d").date()
        except Exception:
            return None

    @classmethod
    def _es_dia_pasado(cls, fecha_str):
        f = cls._parsear_fecha(fecha_str)
        return bool(f and f < date.today())

    @classmethod
    def _es_dia_futuro(cls, fecha_str):
        f = cls._parsear_fecha(fecha_str)
        return bool(f and f > date.today())

    @staticmethod
    def _clave_reporte(id_sesion, fecha):
        return (id_sesion or "sin_sesion", str(fecha)[:10])

    @staticmethod
    def _nombre_reporte(id_sesion, fecha):
        """Nombre estable para que Drive no guarde copias de la misma sesión."""
        fecha_limpia = "".join(
            c for c in str(fecha)[:10] if c.isalnum() or c in ("-", "_")
        ).strip() or "General"
        sesion = f"S{id_sesion}" if id_sesion else "General"
        return f"Reporte_Asistencia_{fecha_limpia}_{sesion}.pdf"

    def _cargar_reportes_subidos(self):
        try:
            filas = self.model.obtener_reportes_subidos() or []
        except Exception as e:
            print(f"--> No se pudo cargar el historial de reportes: {e}")
            return {}

        mapa = {}
        for fila in filas:
            try:
                clave = self._clave_reporte(fila.get("id_sesion"), fila.get("fecha"))
                mapa[clave] = {
                    "nombre": fila.get("nombre_archivo"),
                    "enlace": fila.get("enlace_drive"),
                }
            except Exception:
                continue
        return mapa

    def _consultar_reporte_persistido(self, id_sesion, fecha):
        """Devuelve el reporte ya registrado, consultando la base si hace falta."""
        clave = self._clave_reporte(id_sesion, fecha)
        if clave in self._reportes_subidos:
            return self._reportes_subidos[clave]

        try:
            fila = self.model.obtener_reporte_subido(id_sesion, fecha)
        except Exception as e:
            print(f"--> No se pudo consultar el reporte en BD: {e}")
            return None

        if not fila:
            return None

        info = {
            "nombre": fila.get("nombre_archivo"),
            "enlace": fila.get("enlace_drive"),
        }
        self._reportes_subidos[clave] = info
        return info

    def _obtener_fechas_con_cache(self, id_sesion, forzar=False):
        clave = id_sesion or "sin_sesion"
        if not forzar and clave in self._cache_fechas:
            return self._cache_fechas[clave]
        datos = self.model.obtener_fechas_calendario(id_sesion)
        self._cache_fechas[clave] = datos
        return datos

    def _sincronizar_estado_reporte_vista(self, id_sesion, fecha):
        clave = self._clave_reporte(id_sesion, fecha)
        info = self._reportes_subidos.get(clave)
        if hasattr(self.view, "establecer_estado_reporte"):
            if info:
                self.view.establecer_estado_reporte(
                    nombre_archivo=info.get("nombre"),
                    enlace=info.get("enlace"),
                    ya_subido=True,
                )
            else:
                self.view.establecer_estado_reporte(
                    nombre_archivo=None,
                    enlace=None,
                    ya_subido=False,
                )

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
        self._sincronizar_estado_reporte_vista(id_sesion=id_sesion, fecha=fecha_str)

        if self._es_dia_futuro(fecha_str):
            self.view.cargar_datos(
                lista_profesores=[],
                fecha=fecha_str,
                momento=momento,
                mensaje_vacio="No se puede tomar lista en sesiones posteriores al día actual.",
                solo_lectura=True,
            )
            return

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
            ya_guardada = any(
                bool(prof.get("tiene_registro")) for prof in profesores
            )
            self.view.cargar_datos(
                lista_profesores=profesores,
                fecha=fecha_str,
                momento=momento,
                solo_lectura=True,
                asistencia_guardada=ya_guardada,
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
        # Una vez guardado un momento, la lista se vuelve de solo lectura.
        # El estado se deduce de la propia tabla de asistencias, por lo que
        # se conserva aunque la aplicación se cierre y se vuelva a abrir.
        ya_guardada = any(
            bool(prof.get("tiene_registro")) for prof in profesores
        )
        self.view.cargar_datos(
            lista_profesores=profesores,
            fecha=fecha_str,
            momento=momento,
            solo_lectura=ya_guardada,
            asistencia_guardada=ya_guardada,
        )

    def _validar_registros_antes_de_guardar(self, datos):
        if not datos:
            return False, "No hay información de asistencia lista para guardar."

        fecha_val = datos.get("fecha", "")
        if self._es_dia_futuro(fecha_val):
            return False, "No se puede tomar lista para una fecha posterior al día actual."

        if self._es_dia_pasado(fecha_val):
            return False, "La asistencia de días anteriores no puede modificarse."

        if not datos.get("id_sesion"):
            return False, "Selecciona una convocatoria vigente antes de guardar la asistencia."

        if datos.get("momento") not in MOMENTOS_REQUERIDOS:
            return False, "Selecciona un momento válido (Inicio, Mitad o Final de Sesión)."

        registros = datos.get("registros") or {}
        if not registros:
            return False, "No hay docentes en la lista para registrar asistencia."

        for prof_id, det in registros.items():
            estado = (det or {}).get("estado")
            if estado not in ("Presente", "Ausente", "Retardo", "Justificado"):
                return False, f"Estatus inválido detectado para el docente #{prof_id}."

            if estado == "Retardo":
                try:
                    minutos = int(str((det or {}).get("minutos", 0)).strip())
                except (ValueError, TypeError):
                    return False, f"Los minutos de retardo para el docente #{prof_id} deben ser un número entero."
                if minutos < 0:
                    return False, "Los minutos de retardo no pueden ser negativos."

            if estado == "Justificado":
                motivo = ((det or {}).get("motivo") or "").strip()
                if not motivo or motivo == "Sin motivo":
                    return False, f"Selecciona un motivo válido para el docente #{prof_id} en estatus Justificado."

        return True, ""

    def guardar_asistencia(self):
        if self._guardando:
            return

        self._guardando = True
        try:
            self.view.btn_guardar_asistencia.configure(state="disabled")
            datos = self.view.obtener_datos_para_guardar()

            valido, mensaje = self._validar_registros_antes_de_guardar(datos)
            if not valido:
                if "días anteriores" in mensaje:
                    messagebox.showinfo("Solo consulta", mensaje)
                else:
                    messagebox.showwarning("Validación de asistencia", mensaje)
                return

            if self.model.existe_asistencia_momento(
                datos["id_sesion"], datos["fecha"], datos["momento"]
            ):
                messagebox.showinfo(
                    "Asistencia ya guardada",
                    "La asistencia de este momento ya fue guardada y no se "
                    "volverá a registrar.\n\n"
                    "Puedes consultarla en la lista; para otro momento de la "
                    "sesión selecciona Inicio, Mitad o Final.",
                )
                self._al_cambiar_fecha()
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
                    f"Se guardó la asistencia del {datos['fecha']} "
                    f"({guardados} docentes).\n\n"
                    "Este momento quedó guardado una sola vez y ya no puede "
                    "modificarse desde esta pantalla.",
                )
                self._al_cambiar_fecha()
            else:
                messagebox.showerror(
                    "Error",
                    "No se pudo guardar la asistencia en la base de datos. Revisa la consola para ver el detalle.",
                )
        finally:
            self._guardando = False
            if not getattr(self.view, "_solo_lectura", False):
                try:
                    self.view.btn_guardar_asistencia.configure(state="normal")
                except Exception:
                    pass

    def _momentos_faltantes(self, id_sesion, fecha):
        faltantes = []
        for momento in MOMENTOS_REQUERIDOS:
            filas_momento = self.model.obtener_asistencias_dia(
                id_sesion=id_sesion,
                fecha=fecha,
                momento=momento,
            )
            if not filas_momento:
                faltantes.append(momento)
        return faltantes

    def _construir_filas_sin_pase_previo(self, id_sesion, fecha):
        profesores = self.model.obtener_docentes_con_asistencia(
            id_sesion=id_sesion,
            fecha=fecha,
            momento="Inicio de Sesión",
        ) or []
        filas = []
        for momento in MOMENTOS_REQUERIDOS:
            for prof in profesores:
                filas.append({
                    "fecha": fecha,
                    "momento": momento,
                    "docente": prof.get("nombre", ""),
                    "estatus": prof.get("estatus") or "Ausente",
                    "minutos_retardo": int(prof.get("minutos_retardo") or 0),
                    "motivo_justificacion": prof.get("motivo_justificacion") or "Sin pase de lista previo",
                })
        return filas

    def generar_reporte_drive(self):
        if self._generando_reporte:
            return

        # La guardia se activa antes de consultar la base o Drive para que
        # un doble clic no alcance a iniciar dos subidas en paralelo.
        self._generando_reporte = True
        id_sesion = None
        fecha = None
        try:
            try:
                self.view.btn_generar_reporte.configure(state="disabled")
            except Exception:
                pass

            filtros = self.view.obtener_filtros_actuales() or {}
            id_sesion = filtros.get("id_sesion")
            fecha = filtros.get("fecha")

            if not fecha:
                messagebox.showwarning(
                    "Sin fecha",
                    "Selecciona una fecha activa válida antes de generar el reporte.",
                )
                return

            if self._es_dia_futuro(fecha):
                messagebox.showwarning(
                    "Fecha posterior al día actual",
                    "No se puede tomar lista ni generar reporte para fechas posteriores al día actual.",
                )
                return

            previo = self._consultar_reporte_persistido(id_sesion, fecha)
            if previo:
                self._sincronizar_estado_reporte_vista(
                    id_sesion=id_sesion, fecha=fecha
                )
                messagebox.showinfo(
                    "Reporte ya subido",
                    f"El reporte de la fecha {fecha} ya fue subido a Google Drive "
                    f"({previo.get('nombre')}).\n\n"
                    "Para evitar duplicados y saturar Drive, no se volverá a subir. "
                    "Puedes consultarlo con el botón 'Abrir en Drive'.",
                )
                return

            es_pasado = self._es_dia_pasado(fecha)
            faltantes = self._momentos_faltantes(id_sesion=id_sesion, fecha=fecha)

            if faltantes and not es_pasado:
                lista_faltantes = "\n".join(f"• {m}" for m in faltantes)
                messagebox.showwarning(
                    "Pase de lista incompleto",
                    "El reporte solo puede generarse cuando se haya tomado lista en los tres momentos de la reunión.\n\n"
                    f"Momentos pendientes para {fecha}:\n{lista_faltantes}",
                )
                return

            if faltantes and es_pasado:
                filas = self.model.obtener_reporte_asistencias(
                    id_sesion=id_sesion, fecha=fecha
                )
                if not filas:
                    filas = self._construir_filas_sin_pase_previo(
                        id_sesion=id_sesion, fecha=fecha
                    )
            else:
                filas = self.model.obtener_reporte_asistencias(
                    id_sesion=id_sesion, fecha=fecha
                )

            if not filas:
                messagebox.showwarning(
                    "Sin registros",
                    "No se encontraron registros para generar el reporte.",
                )
                return

            try:
                from models.reporte_service import ReporteService

                servicio = ReporteService()
                resultado = servicio.generar_y_subir_asistencias(
                    filas,
                    etiqueta=fecha,
                    subcarpeta="Reportes",
                    nombre_archivo=self._nombre_reporte(id_sesion, fecha),
                )
            except Exception as e:
                print(f"--> Error al generar el reporte de asistencias: {e}")
                messagebox.showerror(
                    "Error",
                    "No se pudo generar o subir el reporte PDF a Google Drive.",
                )
                return

            if not resultado or not resultado.get("enlace"):
                messagebox.showerror(
                    "Error",
                    "No se pudo generar o subir el reporte PDF a Google Drive.",
                )
                return

            registro = None
            try:
                registro = self.model.registrar_reporte_subido(
                    id_sesion=id_sesion,
                    fecha=fecha,
                    nombre_archivo=resultado["nombre"],
                    enlace_drive=resultado["enlace"],
                )
            except Exception as e:
                print(f"--> No se pudo registrar el reporte en BD: {e}")

            clave = self._clave_reporte(id_sesion, fecha)
            enlace_para_abrir = resultado["enlace"]
            nombre_para_mostrar = resultado["nombre"]

            if registro and registro.get("enlace_drive"):
                enlace_guardado = registro["enlace_drive"]
                nombre_guardado = (
                    registro.get("nombre_archivo") or resultado["nombre"]
                )
                # Si otra instancia registró primero la misma sesión y
                # fecha, se descarta la copia que acabamos de subir.
                if enlace_guardado != resultado["enlace"]:
                    try:
                        drive = getattr(servicio, "drive", None)
                        if drive is None:
                            drive = servicio._obtener_drive()
                        drive.eliminar_archivo(resultado["enlace"])
                    except Exception as e:
                        print(f"--> No se pudo eliminar la copia duplicada: {e}")
                self._reportes_subidos[clave] = {
                    "nombre": nombre_guardado,
                    "enlace": enlace_guardado,
                }
                enlace_para_abrir = enlace_guardado
                nombre_para_mostrar = nombre_guardado
            else:
                self._reportes_subidos[clave] = {
                    "nombre": resultado["nombre"],
                    "enlace": resultado["enlace"],
                }

            self._sincronizar_estado_reporte_vista(
                id_sesion=id_sesion, fecha=fecha
            )

            abrir = messagebox.askyesno(
                "Reporte PDF en Drive",
                f"El reporte '{nombre_para_mostrar}' se subió a Google Drive.\n\n"
                "¿Deseas abrirlo ahora en tu navegador?",
            )
            if abrir:
                enlace = str(enlace_para_abrir).strip()
                try:
                    if os.name == "nt":
                        os.startfile(enlace)
                    else:
                        webbrowser.open(enlace)
                except Exception:
                    webbrowser.open(enlace)
        finally:
            self._generando_reporte = False
            try:
                self._sincronizar_estado_reporte_vista(
                    id_sesion=id_sesion, fecha=fecha
                )
            except Exception:
                pass