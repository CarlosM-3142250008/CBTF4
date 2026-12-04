from tkinter import messagebox

from models.dashboard_model import DashboardModel


class DashboardController:
    def __init__(self, view, usuario_datos, on_logout=None):
        self.view = view
        self.usuario = usuario_datos
        self.on_logout = on_logout
        self.model = DashboardModel()

        # Obtención precisa del id_rol y del rol desde la base de datos
        self.id_rol = self.usuario.get('id_rol', 3)
        
        # Mapeo por defecto si el texto viniera vacío (1: Jefe de Academia, 2: Coordinador de Academia, 3: Docente)
        mapa_roles = {1: "Jefe de Academia", 2: "Coordinador de Academia", 3: "Docente"}
        self.rol = self.usuario.get('rol') or mapa_roles.get(self.id_rol, "Docente")

        # El administrador del sistema es el Jefe de Academia (rol 1).
        # Se acepta también el nombre "Administrador" por si el rol se renombra en la BD.
        self.es_administrador = (
            self.id_rol == 1
            or str(self.rol).strip().lower() in ("administrador", "jefe de academia")
        )

        # Configurar información del usuario logueado en el encabezado
        nombre_usr = f"{self.usuario.get('nombre', '')}".strip()
        self.view.actualizar_usuario_header(nombre_usr, self.rol)

        # Los módulos se crean en la primera navegación para que el panel
        # principal aparezca sin construir cuatro pantallas completas.
        self.vista_convocatorias = None
        self.vista_avisos_mat = None
        self.vista_asistencia = None
        self.vista_usuarios = None
        self.controller_convocatorias = None
        self.controller_avisos_mat = None
        self.controller_asistencia = None
        self.controller_usuarios = None
        self._panel_after_id = None
        self._construccion_after_id = None
        self._construccion_clave = None
        self._modulo_actual = "dashboard"
        self._datos_panel_cargados = False

        # Cargar datos iniciales del Panel Principal
        self.cargar_datos_panel_principal()

        # Aplicar restricciones en la barra lateral según el rol real.
        self.view.aplicar_restricciones_sidebar(
            self.rol, es_jefe=self.es_administrador
        )

        # Enlazar eventos de los botones de la barra lateral
        self.view.btn_nav_dashboard.configure(command=self.mostrar_dashboard)
        self.view.btn_nav_convocatorias.configure(command=self.mostrar_convocatorias)
        self.view.btn_nav_materiales.configure(command=self.mostrar_avisos_materiales)
        self.view.btn_nav_asistencia.configure(command=self.mostrar_asistencia)

        if hasattr(self.view, 'btn_nav_usuarios') and self.view.btn_nav_usuarios:
            self.view.btn_nav_usuarios.configure(command=self.mostrar_usuarios)

        self.view.btn_logout.configure(command=self.cerrar_sesion)
        self.view.sidebar.establecer_accion_logo(self.mostrar_dashboard)
        self.view.marcar_nav("dashboard")

    def es_docente(self):
        """Verifica si el usuario actual es Docente por ID (3) o por nombre."""
        return self.id_rol == 3 or str(self.rol).strip().lower() == "docente"

    def ajustar_subvistas_segun_rol(self):
        """Aplica restricciones a los módulos que ya hayan sido creados."""
        if self.vista_convocatorias is not None and self.es_docente():
            # Ocultar formulario de creación en Convocatorias y expandir la lista
            if hasattr(self.vista_convocatorias, "frame_form"):
                self.vista_convocatorias.frame_form.grid_forget()
                self.vista_convocatorias.frame_lista.grid(
                    row=0, column=0, columnspan=2, sticky="nsew"
                )

        if self.vista_avisos_mat is not None:
            # En Avisos y Materiales se ocultan los formularios y botones de alta,
            # conservando las dos columnas de consulta.
            if hasattr(self.vista_avisos_mat, "configurar_modo_lectura"):
                self.vista_avisos_mat.configurar_modo_lectura(self.es_docente())
            elif self.es_docente() and hasattr(self.vista_avisos_mat, "frame_formularios"):
                self.vista_avisos_mat.frame_formularios.grid_forget()

    def _crear_modulo_convocatorias(self):
        if self.vista_convocatorias is not None:
            return

        from controllers.convocatorias_controller import ConvocatoriasController
        from views.convocatorias_view import ConvocatoriasView

        self.vista_convocatorias = ConvocatoriasView(self.view.main_container)
        self.controller_convocatorias = ConvocatoriasController(
            self.vista_convocatorias,
            es_admin=self.es_administrador,
        )
        self.ajustar_subvistas_segun_rol()

    def _crear_modulo_avisos_materiales(self):
        if self.vista_avisos_mat is not None:
            return

        from controllers.avisos_materiales_controller import AvisosMaterialesController
        from views.avisos_materiales_view import AvisosMaterialesView

        self.vista_avisos_mat = AvisosMaterialesView(self.view.main_container)
        self.controller_avisos_mat = AvisosMaterialesController(
            self.vista_avisos_mat,
            self.usuario.get('id_usuario', 1),
            es_admin=self.es_administrador,
        )
        self.ajustar_subvistas_segun_rol()

    def _crear_modulo_asistencia(self):
        if self.vista_asistencia is not None:
            return

        from controllers.asistencia_controller import AsistenciaController
        from views.asistencia_view import AsistenciaView

        self.vista_asistencia = AsistenciaView(self.view.main_container)
        self.controller_asistencia = AsistenciaController(self.vista_asistencia)

    def _crear_modulo_usuarios(self):
        if self.vista_usuarios is not None:
            return

        from controllers.insertar_usuarios_controller import UsuariosController
        from views.insertar_usuarios_view import UsuariosView

        self.vista_usuarios = UsuariosView(self.view.main_container)
        self.controller_usuarios = UsuariosController(
            self.vista_usuarios,
            es_admin=self.es_administrador,
            id_usuario_actual=self.usuario.get('id_usuario'),
            usuario_actual=self.usuario.get('usuario'),
        )

    def cargar_datos_panel_principal(self):
        """Dibuja los esqueletos y actualiza el panel al siguiente ciclo."""
        if self._panel_after_id is not None:
            try:
                self.view.after_cancel(self._panel_after_id)
            except Exception:
                pass
            self._panel_after_id = None

        self._datos_panel_cargados = False
        self.view.mostrar_cargando_panel()
        self._panel_after_id = self.view.after(50, self._cargar_datos_panel_principal)

    def _cargar_datos_panel_principal(self):
        self._panel_after_id = None
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        kpis = self.model.obtener_kpis()
        convocatorias = self.model.obtener_convocatorias_recientes()
        avisos = self.model.obtener_avisos_recientes()

        self.view.actualizar_kpis(kpis)
        self.view.mostrar_convocatorias(convocatorias)
        self.view.mostrar_avisos(avisos)
        self._datos_panel_cargados = True

    def _programar_construccion(self, clave, callback):
        """Programa la construcción de una vista tras pintar su esqueleto."""
        self._cancelar_construccion()
        self._construccion_clave = clave
        self._construccion_after_id = self.view.after(20, callback)

    def _cancelar_construccion(self, excepto=None):
        if self._construccion_after_id is None:
            return
        if self._construccion_clave == excepto:
            return
        try:
            self.view.after_cancel(self._construccion_after_id)
        except Exception:
            pass
        self._construccion_after_id = None
        self._construccion_clave = None

    def _cancelar_cargas_pendientes(self, excepto=None):
        """Cancela consultas de módulos que ya no están visibles."""
        self._cancelar_construccion(excepto)

        for clave, controlador in (
            ("convocatorias", self.controller_convocatorias),
            ("materiales", self.controller_avisos_mat),
            ("asistencia", self.controller_asistencia),
            ("usuarios", self.controller_usuarios),
        ):
            if controlador is None or clave == excepto:
                continue
            after_id = getattr(controlador, "_carga_after_id", None)
            if after_id is not None:
                try:
                    controlador.view.after_cancel(after_id)
                except Exception:
                    pass
                controlador._carga_after_id = None

        if excepto != "dashboard" and self._panel_after_id is not None:
            try:
                self.view.after_cancel(self._panel_after_id)
            except Exception:
                pass
            self._panel_after_id = None

    def _programar_refresco_panel(self):
        """Refresca el panel sin esqueletos para no hacer parpadear el contenido."""
        if self._panel_after_id is not None:
            try:
                self.view.after_cancel(self._panel_after_id)
            except Exception:
                pass
        self._panel_after_id = self.view.after(1, self._cargar_datos_panel_principal)

    def _desplazar_panel_al_inicio(self):
        try:
            self.view.scroll_content._parent_canvas.yview_moveto(0)
        except Exception:
            pass

    def mostrar_dashboard(self):
        """Regresa al panel principal sin recargarlo si ya está visible."""
        if self._modulo_actual == "dashboard":
            self.view.mostrar_pantalla_dashboard()
            self._desplazar_panel_al_inicio()
            return

        self._cancelar_cargas_pendientes(excepto="dashboard")
        self._modulo_actual = "dashboard"
        self.view.marcar_nav("dashboard")
        self.view.mostrar_pantalla_dashboard()

        if self._datos_panel_cargados:
            # Refresco silencioso: conserva las tarjetas visibles y solo las
            # reconstruye si los datos realmente cambiaron.
            self._programar_refresco_panel()
        else:
            self.cargar_datos_panel_principal()
        self._desplazar_panel_al_inicio()

    def mostrar_convocatorias(self):
        if self._modulo_actual == "convocatorias":
            return

        self._cancelar_cargas_pendientes(excepto="convocatorias")
        self._modulo_actual = "convocatorias"
        self.view.marcar_nav("convocatorias")
        self.view.actualizar_titulo_header(
            "Gestión de Convocatorias", "calendar-days"
        )

        if self.vista_convocatorias is None:
            # El esqueleto aparece de inmediato; la vista real se construye
            # en el siguiente ciclo para no dejar el área en blanco.
            self.view.mostrar_esqueleto_seccion("convocatorias")
            self._programar_construccion(
                "convocatorias", self._construir_convocatorias_y_mostrar
            )
            return

        self.view.cambiar_vista_modulo(self.vista_convocatorias)
        self._cargar_convocatorias_si_hace_falta()

    def _construir_convocatorias_y_mostrar(self):
        self._construccion_after_id = None
        self._construccion_clave = None
        if self._modulo_actual != "convocatorias":
            return
        self._crear_modulo_convocatorias()
        self.view.cambiar_vista_modulo(self.vista_convocatorias)
        self._cargar_convocatorias_si_hace_falta()

    def _cargar_convocatorias_si_hace_falta(self):
        if self.controller_convocatorias is None:
            return
        if not self.controller_convocatorias._datos_cargados:
            self.controller_convocatorias.cargar_convocatorias()
            self.vista_convocatorias.after_idle(
                self.vista_convocatorias.desplazar_lista_al_inicio
            )

    def mostrar_avisos_materiales(self):
        if self._modulo_actual == "materiales":
            return

        self._cancelar_cargas_pendientes(excepto="materiales")
        self._modulo_actual = "materiales"
        self.view.marcar_nav("materiales")
        self.view.actualizar_titulo_header(
            "Avisos y Recursos Materiales", "folder-open"
        )

        if self.vista_avisos_mat is None:
            self.view.mostrar_esqueleto_seccion("materiales")
            self._programar_construccion(
                "materiales", self._construir_avisos_materiales_y_mostrar
            )
            return

        self.view.cambiar_vista_modulo(self.vista_avisos_mat)
        self._cargar_avisos_materiales_si_hace_falta()

    def _construir_avisos_materiales_y_mostrar(self):
        self._construccion_after_id = None
        self._construccion_clave = None
        if self._modulo_actual != "materiales":
            return
        self._crear_modulo_avisos_materiales()
        self.view.cambiar_vista_modulo(self.vista_avisos_mat)
        self._cargar_avisos_materiales_si_hace_falta()

    def _cargar_avisos_materiales_si_hace_falta(self):
        if self.controller_avisos_mat is None:
            return
        if not self.controller_avisos_mat._datos_cargados:
            self.controller_avisos_mat.cargar_datos()
            self.vista_avisos_mat.after_idle(
                self.vista_avisos_mat.ir_a_avisos
            )

    def mostrar_asistencia(self):
        """Módulo exclusivo del Jefe de Academia (rol 1)."""
        if not self.es_administrador:
            messagebox.showwarning(
                "Acceso Restringido",
                "El Control de Asistencia está reservado para el Jefe de Academia.",
            )
            return

        if self._modulo_actual == "asistencia":
            return

        self._cancelar_cargas_pendientes(excepto="asistencia")
        self._modulo_actual = "asistencia"
        self.view.marcar_nav("asistencia")
        self.view.actualizar_titulo_header(
            "Registro y Control de Asistencias", "clipboard-check"
        )

        if self.vista_asistencia is None:
            self.view.mostrar_esqueleto_seccion("asistencia")
            self._programar_construccion(
                "asistencia", self._construir_asistencia_y_mostrar
            )
            return

        self.view.cambiar_vista_modulo(self.vista_asistencia)
        self._cargar_asistencia_si_hace_falta()

    def _construir_asistencia_y_mostrar(self):
        self._construccion_after_id = None
        self._construccion_clave = None
        if self._modulo_actual != "asistencia":
            return
        self._crear_modulo_asistencia()
        self.view.cambiar_vista_modulo(self.vista_asistencia)
        self._cargar_asistencia_si_hace_falta()

    def _cargar_asistencia_si_hace_falta(self):
        if self.controller_asistencia is None:
            return
        if (
            not self.controller_asistencia._datos_cargados
            and self.controller_asistencia._carga_after_id is None
        ):
            self.controller_asistencia.cargar_profesores()

    def mostrar_usuarios(self):
        """Bloquea el módulo únicamente para Docentes. Permite paso a Jefe y Coordinador."""
        if self.es_docente():
            messagebox.showwarning("Acceso Restringido", "Los docentes no cuentan con permisos para gestionar usuarios.")
            return

        if self._modulo_actual == "usuarios":
            return

        self._cancelar_cargas_pendientes(excepto="usuarios")
        self._modulo_actual = "usuarios"
        self.view.actualizar_titulo_header(
            "Administración de Usuarios del Sistema", "users-round"
        )
        self.view.marcar_nav("usuarios")

        if self.vista_usuarios is None:
            self.view.mostrar_esqueleto_seccion("usuarios")
            self._programar_construccion(
                "usuarios", self._construir_usuarios_y_mostrar
            )
            return

        self.view.cambiar_vista_modulo(self.vista_usuarios)
        self._cargar_usuarios_si_hace_falta()

    def _construir_usuarios_y_mostrar(self):
        self._construccion_after_id = None
        self._construccion_clave = None
        if self._modulo_actual != "usuarios":
            return
        self._crear_modulo_usuarios()
        self.view.cambiar_vista_modulo(self.vista_usuarios)
        self._cargar_usuarios_si_hace_falta()

    def _cargar_usuarios_si_hace_falta(self):
        if self.controller_usuarios is None:
            return
        if not self.controller_usuarios._datos_cargados:
            self.controller_usuarios.cargar_usuarios()

    def cerrar_sesion(self):
        confirmar = messagebox.askyesno(
            "Cerrar sesión",
            "¿Deseas cerrar tu sesión?\n\nVolverás a la pantalla de acceso.",
            parent=self.view,
        )
        if not confirmar:
            return

        self._cancelar_cargas_pendientes()
        callback = self.on_logout
        try:
            self.view.destroy()
        finally:
            if callable(callback):
                callback()