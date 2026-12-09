import unicodedata

import customtkinter as ctk

from views.dropdown import Dropdown
from views.icons import GRIS_OSCURO, VERDE, icono
from views.skeleton import SkeletonLista
from views.typography import (
    fuente,
    fuente_dato,
    fuente_etiqueta,
    fuente_titulo,
)
from views.palette import TEXTO_INVERSO
from views.ui_utils import (
    COLOR_EDITAR_FONDO,
    COLOR_INPUT_BG,
    COLOR_INPUT_BORDER,
    COLOR_PLACEHOLDER,
    COLOR_PRIMARIO,
    COLOR_PRIMARIO_HOVER,
    COLOR_TEXTO,
    COLOR_TEXTO_SUAVE,
    COLOR_TITULO,
    crear_boton_editar,
    crear_boton_eliminar,
    crear_tarjeta_tinte,
    paleta_tarjeta,
)


COLOR_ROL = {
    "Jefe de Academia": ("#1E3A2E", "#F5F6EF"),
    "Coordinador de Academia": ("#E3E7D9", "#3E5A3F"),
    "Docente": ("#EFF1E8", "#5F705A"),
}

MAX_LONGITUD_NOMBRE = 60
MAX_LONGITUD_USUARIO = 30
MAX_LONGITUD_PASSWORD = 128


class UsuariosView(ctk.CTkFrame):
    def __init__(self, parent_container):
        super().__init__(parent_container, fg_color="transparent")

        self.grid_columnconfigure((0, 1), weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.COLOR_LABEL = COLOR_TEXTO
        self.COLOR_ENTRY_BG = COLOR_INPUT_BG
        self.COLOR_ENTRY_BORDER = COLOR_INPUT_BORDER
        self.COLOR_TEXT_INSIDE = COLOR_TEXTO
        self.COLOR_PLACEHOLDER = COLOR_PLACEHOLDER

        # Permisos de administrador (los controla el DashboardController / UsuariosController)
        self.puede_eliminar = False
        self.puede_editar = False
        self.puede_ver_password = False
        self.on_eliminar_usuario = None
        self.on_editar_usuario = None
        self.on_cancelar_edicion = None

        self.id_usuario_actual = None
        self.usuario_actual = None

        self._en_edicion = False
        self._usuarios = []
        self._datos_cargados = False
        self._filtro_after_id = None

        self._crear_formulario()
        self._crear_directorio()
        self._vincular_limites_escritura()

    def _crear_formulario(self):
        paleta = paleta_tarjeta("bronce")
        self.frame_form = ctk.CTkFrame(self, fg_color="white", corner_radius=18)
        self.frame_form.grid(row=0, column=0, padx=(0, 8), pady=0, sticky="new")

        header_form = ctk.CTkFrame(self.frame_form, fg_color="transparent")
        header_form.pack(fill="x", padx=20, pady=(16, 8))
        self.lbl_subtitulo_form = ctk.CTkLabel(
            header_form,
            text="ALTA DE USUARIO",
            font=fuente_etiqueta(8),
            text_color=COLOR_PRIMARIO,
        )
        self.lbl_subtitulo_form.pack(anchor="w")

        self.lbl_titulo_form = ctk.CTkLabel(
            header_form,
            text="  Registrar Nuevo Usuario",
            image=icono("user-plus", 19, COLOR_PRIMARIO),
            compound="left",
            font=fuente_titulo(17),
            text_color=COLOR_TITULO,
        )
        self.lbl_titulo_form.pack(anchor="w", pady=(1, 0))

        self.lbl_desc_form = ctk.CTkLabel(
            header_form,
            text="Completa los datos para crear una cuenta (mín. 6 caracteres en contraseña).",
            font=fuente(10),
            text_color=COLOR_TEXTO_SUAVE,
        )
        self.lbl_desc_form.pack(anchor="w")

        cuerpo = ctk.CTkFrame(self.frame_form, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        campos = ctk.CTkFrame(cuerpo, fg_color="transparent")
        campos.pack(fill="x", pady=(4, 0))
        campos.grid_columnconfigure((0, 1), weight=1, uniform="campo")

        def etiqueta(texto, fila, columna):
            margen = (0, 6) if columna == 0 else (6, 0)
            ctk.CTkLabel(
                campos,
                text=texto,
                font=fuente_etiqueta(9),
                text_color=COLOR_TEXTO_SUAVE,
            ).grid(row=fila, column=columna, sticky="w", padx=margen, pady=(10, 1))

        def margen(columna):
            return (0, 6) if columna == 0 else (6, 0)

        def campo(placeholder, fila, columna, tipo=None, show=None):
            etiqueta(tipo or placeholder, fila, columna)
            entrada = ctk.CTkEntry(
                campos,
                placeholder_text=placeholder,
                show=show or "",
                fg_color=self.COLOR_ENTRY_BG,
                border_color=self.COLOR_ENTRY_BORDER,
                text_color=self.COLOR_TEXT_INSIDE,
                placeholder_text_color=self.COLOR_PLACEHOLDER,
                font=fuente_dato(11) if "usuario" in (tipo or "").lower() else fuente(11),
            )
            entrada.grid(
                row=fila + 1,
                column=columna,
                sticky="ew",
                padx=margen(columna),
                pady=(0, 2),
            )
            return entrada

        self.entry_nombre = campo("Ej. María", 0, 0, "NOMBRE(S)")
        self.entry_ape_pat = campo("Ej. López", 0, 1, "APELLIDO PATERNO")
        self.entry_ape_mat = campo("Ej. Gómez", 2, 0, "APELLIDO MATERNO")
        self.entry_usuario = campo("Ej. mlopez", 2, 1, "USUARIO")

        self._campos_password = []

        def boton_ojo(contenedor, al_mostrar, al_ocultar):
            boton = ctk.CTkButton(
                contenedor,
                text="",
                image=icono("eye", 14, COLOR_PRIMARIO),
                width=30,
                height=28,
                corner_radius=8,
                fg_color="transparent",
                hover_color=COLOR_EDITAR_FONDO,
                border_width=0,
            )
            boton.bind("<ButtonPress-1>", lambda _evento: al_mostrar())
            boton.bind("<ButtonRelease-1>", lambda _evento: al_ocultar())
            boton.bind("<Leave>", lambda _evento: al_ocultar())
            return boton

        def campo_password(placeholder, fila, columna, tipo):
            etiqueta(tipo, fila, columna)
            contenedor = ctk.CTkFrame(campos, fg_color="transparent")
            contenedor.grid(
                row=fila + 1,
                column=columna,
                sticky="ew",
                padx=margen(columna),
                pady=(0, 2),
            )
            contenedor.grid_columnconfigure(0, weight=1)

            entrada = ctk.CTkEntry(
                contenedor,
                placeholder_text=placeholder,
                show="•",
                fg_color=self.COLOR_ENTRY_BG,
                border_color=self.COLOR_ENTRY_BORDER,
                text_color=self.COLOR_TEXT_INSIDE,
                placeholder_text_color=self.COLOR_PLACEHOLDER,
                font=fuente(11),
            )
            entrada.grid(row=0, column=0, sticky="ew")

            boton = boton_ojo(
                contenedor,
                lambda entrada=entrada: entrada.configure(show=""),
                lambda entrada=entrada: entrada.configure(show="•"),
            )
            boton.grid(row=0, column=1, padx=(6, 0))

            self._campos_password.append((entrada, boton))
            return entrada

        self.entry_password = campo_password("Contraseña (mín. 6)", 4, 0, "CONTRASEÑA")
        self.entry_password_confirmacion = campo_password(
            "Repite contraseña", 6, 0, "CONFIRMAR CONTRASEÑA"
        )
        self.lbl_ayuda_password = ctk.CTkLabel(
            campos,
            text="Mínimo 6 caracteres; debe coincidir.",
            font=fuente(9),
            text_color=COLOR_TEXTO_SUAVE,
        )
        self.lbl_ayuda_password.grid(
            row=7, column=1, sticky="w", padx=margen(1), pady=(6, 0)
        )

        self.lbl_password_actual_titulo = ctk.CTkLabel(
            campos,
            text="CONTRASEÑA ACTUAL (PROTEGIDA)",
            font=fuente_etiqueta(9),
            text_color=COLOR_TEXTO_SUAVE,
        )
        self.lbl_password_actual_titulo.grid(
            row=6, column=1, sticky="w", padx=margen(1), pady=(10, 1)
        )
        self.lbl_password_actual_titulo.grid_remove()

        self.frame_password_actual = ctk.CTkFrame(
            campos, fg_color="transparent"
        )
        self.frame_password_actual.grid(
            row=7, column=1, sticky="ew", padx=margen(1), pady=(0, 2)
        )
        self.frame_password_actual.grid_columnconfigure(0, weight=1)
        self.frame_password_actual.grid_remove()

        self.entry_password_actual = ctk.CTkEntry(
            self.frame_password_actual,
            show="•",
            state="readonly",
            fg_color=self.COLOR_ENTRY_BG,
            border_color=self.COLOR_ENTRY_BORDER,
            text_color=self.COLOR_TEXT_INSIDE,
            font=fuente(11),
        )
        self.entry_password_actual.grid(row=0, column=0, sticky="ew")

        self.btn_password_actual = boton_ojo(
            self.frame_password_actual,
            lambda: self.entry_password_actual.configure(show=""),
            lambda: self.entry_password_actual.configure(show="•"),
        )
        self.btn_password_actual.grid(row=0, column=1, padx=(6, 0))

        etiqueta("ROL DEL USUARIO", 4, 1)
        self.combo_rol = Dropdown(
            campos,
            values=["Docente", "Coordinador de Academia", "Jefe de Academia"],
            width=200,
            height=30,
            font=fuente(11),
            dropdown_font=fuente(11),
        )
        self.combo_rol.grid(
            row=5,
            column=1,
            sticky="ew",
            padx=margen(1),
            pady=(0, 2),
        )

        pie = ctk.CTkFrame(cuerpo, fg_color="transparent")
        pie.pack(fill="x", side="bottom", pady=(16, 0))

        ctk.CTkFrame(pie, height=1, fg_color=paleta["borde"]).pack(
            fill="x", pady=(0, 10)
        )
        ctk.CTkLabel(
            pie,
            text="  El rol asignado define los módulos a los que podrá acceder la cuenta.",
            image=icono("lock-keyhole", 14, paleta["acento"]),
            compound="left",
            font=fuente(10),
            text_color=paleta["acento"],
            anchor="w",
            justify="left",
            wraplength=450,
        ).pack(anchor="w", pady=(0, 10))

        botones = ctk.CTkFrame(pie, fg_color="transparent")
        botones.pack(fill="x")
        botones.grid_columnconfigure(0, weight=1)

        self.btn_guardar = ctk.CTkButton(
            botones,
            text="  Crear usuario",
            image=icono("plus", 16, TEXTO_INVERSO),
            compound="left",
            fg_color=COLOR_PRIMARIO,
            hover_color=COLOR_PRIMARIO_HOVER,
            text_color=TEXTO_INVERSO,
            font=fuente_titulo(12),
            height=40,
        )
        self.btn_guardar.grid(row=0, column=0, sticky="ew")

        self.btn_cancelar_edicion = ctk.CTkButton(
            botones,
            text="Cancelar",
            width=96,
            fg_color="#EFF1E8",
            hover_color="#E1E5D7",
            text_color=COLOR_TEXTO_SUAVE,
            font=fuente(11, "bold"),
            height=40,
            command=self._cancelar_edicion,
        )
        self.btn_cancelar_edicion.grid(row=0, column=1, padx=(8, 0))
        self.btn_cancelar_edicion.grid_remove()

    def _limitar_longitud_entrada(self, entrada, maximo):
        def _al_soltar(_evento):
            if getattr(entrada, "_placeholder_text_active", False):
                return
            valor = entrada.get()
            if len(valor) > maximo:
                entrada.delete(maximo, "end")

        entrada.bind("<KeyRelease>", _al_soltar, add="+")

    def _vincular_limites_escritura(self):
        self._limitar_longitud_entrada(self.entry_nombre, MAX_LONGITUD_NOMBRE)
        self._limitar_longitud_entrada(self.entry_ape_pat, MAX_LONGITUD_NOMBRE)
        self._limitar_longitud_entrada(self.entry_ape_mat, MAX_LONGITUD_NOMBRE)
        self._limitar_longitud_entrada(self.entry_usuario, MAX_LONGITUD_USUARIO)
        self._limitar_longitud_entrada(self.entry_password, MAX_LONGITUD_PASSWORD)
        self._limitar_longitud_entrada(
            self.entry_password_confirmacion, MAX_LONGITUD_PASSWORD
        )

    def _crear_directorio(self):
        paleta = paleta_tarjeta("verde")
        self.frame_lista = ctk.CTkFrame(self, fg_color="white", corner_radius=18)
        self.frame_lista.grid(row=0, column=1, padx=(8, 0), pady=0, sticky="nsew")

        header_lista = ctk.CTkFrame(self.frame_lista, fg_color="transparent")
        header_lista.pack(fill="x", padx=20, pady=(16, 8))
        ctk.CTkLabel(
            header_lista,
            text="DIRECTORIO",
            font=fuente_etiqueta(8),
            text_color=paleta["acento"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            header_lista,
            text="  Usuarios Registrados",
            image=icono("users-round", 19, paleta["acento"]),
            compound="left",
            font=fuente_titulo(17),
            text_color=COLOR_TEXTO,
        ).pack(anchor="w", pady=(1, 0))
        ctk.CTkLabel(
            header_lista,
            text="Consulta, edita o administra las cuentas y sus permisos.",
            font=fuente(10),
            text_color=COLOR_TEXTO_SUAVE,
        ).pack(anchor="w")

        self.frame_busqueda = ctk.CTkFrame(
            self.frame_lista,
            fg_color="#F7F8F2",
            corner_radius=14,
        )
        self.frame_busqueda.pack(fill="x", padx=15, pady=(0, 8))
        self.frame_busqueda.grid_columnconfigure(0, weight=1)

        self.entry_busqueda_usuarios = ctk.CTkEntry(
            self.frame_busqueda,
            placeholder_text="Buscar por nombre, usuario, rol o ID...",
            fg_color="white",
            border_color=COLOR_INPUT_BORDER,
            text_color=COLOR_TEXTO,
            placeholder_text_color=COLOR_PLACEHOLDER,
            font=fuente(11),
            height=32,
        )
        self.entry_busqueda_usuarios.grid(
            row=0, column=0, columnspan=2, padx=9, pady=(8, 4), sticky="ew"
        )
        self.entry_busqueda_usuarios.bind(
            "<KeyRelease>",
            lambda _evento: self._programar_filtro_usuarios(),
        )
        self.entry_busqueda_usuarios.bind(
            "<Return>",
            lambda _evento: self._aplicar_filtro_usuarios(),
        )
        self.entry_busqueda_usuarios.bind(
            "<Escape>",
            lambda _evento: self.limpiar_busqueda_usuarios(),
        )

        pie_busqueda = ctk.CTkFrame(self.frame_busqueda, fg_color="transparent")
        pie_busqueda.grid(
            row=1, column=0, columnspan=2, sticky="ew", padx=9, pady=(1, 8)
        )
        pie_busqueda.grid_columnconfigure(0, weight=1)

        self.lbl_resumen_busqueda = ctk.CTkLabel(
            pie_busqueda,
            text="",
            font=fuente(10),
            text_color=COLOR_TEXTO_SUAVE,
            anchor="w",
        )
        self.lbl_resumen_busqueda.grid(row=0, column=0, sticky="w")

        self.btn_limpiar_busqueda = ctk.CTkButton(
            pie_busqueda,
            text="  Limpiar",
            width=80,
            height=23,
            image=icono("x", 10, COLOR_PRIMARIO),
            compound="left",
            fg_color="transparent",
            hover_color=COLOR_EDITAR_FONDO,
            border_width=0,
            text_color=COLOR_PRIMARIO,
            font=fuente(10, "bold"),
            command=self.limpiar_busqueda_usuarios,
        )
        self.btn_limpiar_busqueda.grid(row=0, column=1, sticky="e")
        self.btn_limpiar_busqueda.grid_remove()

        self.scroll_usuarios = ctk.CTkScrollableFrame(
            self.frame_lista, fg_color="transparent"
        )
        self.scroll_usuarios.pack(fill="both", expand=True, padx=15, pady=(0, 15))

    def _cancelar_edicion(self):
        if callable(self.on_cancelar_edicion):
            self.on_cancelar_edicion()
        else:
            self.salir_modo_edicion()

    def cargar_datos_edicion(self, usuario):
        if not usuario:
            return

        self._en_edicion = True
        self.lbl_subtitulo_form.configure(text="EDICIÓN DE USUARIO")
        self.lbl_titulo_form.configure(
            text="  Editar Usuario",
            image=icono("square-pen", 19, COLOR_PRIMARIO),
        )
        self.lbl_desc_form.configure(
            text="Corrige datos o rol. Deja ambas contraseñas vacías para conservar la actual."
        )
        self.entry_password.configure(placeholder_text="Nueva contraseña (mín. 6)")
        self.entry_password_confirmacion.configure(
            placeholder_text="Repite contraseña"
        )

        self.btn_guardar.configure(
            text="  Guardar cambios",
            image=icono("save", 16, TEXTO_INVERSO),
            fg_color=COLOR_PRIMARIO,
            hover_color=COLOR_PRIMARIO_HOVER,
        )
        self.btn_cancelar_edicion.grid()

        for entrada, valor in (
            (self.entry_nombre, usuario.get("nombre") or ""),
            (self.entry_ape_pat, usuario.get("ape_pat") or ""),
            (self.entry_ape_mat, usuario.get("ape_mat") or ""),
            (self.entry_usuario, usuario.get("usuario") or ""),
        ):
            entrada.delete(0, "end")
            entrada.insert(0, valor)

        self.entry_password.delete(0, "end")
        self.entry_password_confirmacion.delete(0, "end")
        self._restablecer_ojos_password()
        self._refrescar_placeholder_password()
        self._cargar_password_actual(usuario)

        rol = usuario.get("rol") or "Docente"
        valores_rol = list(self.combo_rol.cget("values"))
        if rol not in valores_rol:
            valores_rol.append(rol)
            self.combo_rol.configure(values=valores_rol)
        self.combo_rol.set(rol)

        try:
            self.entry_nombre.focus_set()
        except Exception:
            pass

    def salir_modo_edicion(self):
        self._en_edicion = False
        self.lbl_subtitulo_form.configure(text="ALTA DE USUARIO")
        self.lbl_titulo_form.configure(
            text="  Registrar Nuevo Usuario",
            image=icono("user-plus", 19, COLOR_PRIMARIO),
        )
        self.lbl_desc_form.configure(
            text="Completa los datos para crear una cuenta (mín. 6 caracteres en contraseña)."
        )
        self.entry_password.configure(placeholder_text="Contraseña (mín. 6)")
        self.entry_password_confirmacion.configure(
            placeholder_text="Repite contraseña"
        )

        self.btn_guardar.configure(
            text="  Crear usuario",
            image=icono("plus", 16, TEXTO_INVERSO),
            fg_color=COLOR_PRIMARIO,
            hover_color=COLOR_PRIMARIO_HOVER,
        )
        self.btn_cancelar_edicion.grid_remove()
        self._limpiar_password_actual()
        self.limpiar_formulario()

    def _cargar_password_actual(self, usuario):
        if not self.puede_ver_password:
            self._limpiar_password_actual()
            return

        self.lbl_password_actual_titulo.grid()
        self.frame_password_actual.grid()
        self.lbl_ayuda_password.grid_remove()

        self.entry_password_actual.configure(state="normal", show="")
        self.entry_password_actual.delete(0, "end")
        self.entry_password_actual.insert(0, "Contraseña protegida; no se puede mostrar.")
        self.entry_password_actual.configure(state="readonly")

    def _limpiar_password_actual(self):
        if not hasattr(self, "entry_password_actual"):
            return
        self.lbl_password_actual_titulo.grid_remove()
        self.frame_password_actual.grid_remove()
        self.lbl_ayuda_password.grid()

        self.entry_password_actual.configure(state="normal", show="•")
        self.entry_password_actual.delete(0, "end")
        self.entry_password_actual.configure(state="readonly")

    def _leer_entrada_segura(self, entrada):
        if getattr(entrada, "_placeholder_text_active", False):
            return ""
        return entrada.get()

    def obtener_datos_formulario(self):
        return {
            "nombre": self._leer_entrada_segura(self.entry_nombre).strip(),
            "ape_pat": self._leer_entrada_segura(self.entry_ape_pat).strip(),
            "ape_mat": self._leer_entrada_segura(self.entry_ape_mat).strip(),
            "usuario": self._leer_entrada_segura(self.entry_usuario).strip(),
            "password": self._leer_entrada_segura(self.entry_password),
            "password_confirmacion": self._leer_entrada_segura(
                self.entry_password_confirmacion
            ),
            "rol": self.combo_rol.get(),
        }

    def _restablecer_ojos_password(self):
        for entrada, _boton in getattr(self, "_campos_password", []):
            entrada.configure(show="•")
        if hasattr(self, "entry_password_actual"):
            self.entry_password_actual.configure(show="•")

    def _refrescar_placeholder_password(self):
        for entrada, _boton in getattr(self, "_campos_password", []):
            if entrada.get():
                continue
            if getattr(entrada, "_placeholder_text_active", False):
                continue
            try:
                entrada._entry_focus_out()
            except Exception:
                pass

    def limpiar_formulario(self):
        self.entry_nombre.delete(0, "end")
        self.entry_ape_pat.delete(0, "end")
        self.entry_ape_mat.delete(0, "end")
        self.entry_usuario.delete(0, "end")
        self.entry_password.delete(0, "end")
        self.entry_password_confirmacion.delete(0, "end")
        self._restablecer_ojos_password()
        self._refrescar_placeholder_password()

    def mostrar_cargando(self):
        if self._datos_cargados:
            return
        for widget in self.scroll_usuarios.winfo_children():
            widget.destroy()
        SkeletonLista(
            self.scroll_usuarios, filas=4, tono="verde", compacto=True
        )

    def _es_cuenta_actual(self, usuario):
        id_actual = self.id_usuario_actual
        if id_actual is not None:
            try:
                if int(usuario.get("id_usuario")) == int(id_actual):
                    return True
            except (TypeError, ValueError):
                pass

        nombre_actual = (self.usuario_actual or "").strip().casefold()
        nombre_registro = (usuario.get("usuario") or "").strip().casefold()
        return bool(nombre_actual and nombre_registro == nombre_actual)

    @staticmethod
    def _normalizar_texto(texto):
        base = unicodedata.normalize("NFKD", str(texto or ""))
        return "".join(
            caracter
            for caracter in base
            if not unicodedata.combining(caracter)
        ).casefold()

    def _programar_filtro_usuarios(self):
        if not self._datos_cargados:
            return
        if self._filtro_after_id is not None:
            try:
                self.after_cancel(self._filtro_after_id)
            except Exception:
                pass
        self._filtro_after_id = self.after(120, self._aplicar_filtro_usuarios)

    def _aplicar_filtro_usuarios(self):
        if self._filtro_after_id is not None:
            try:
                self.after_cancel(self._filtro_after_id)
            except Exception:
                pass
            self._filtro_after_id = None
        if not self._datos_cargados:
            return
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return

        consulta = self._leer_entrada_segura(self.entry_busqueda_usuarios).strip()
        if not consulta:
            filtrados = list(self._usuarios)
        else:
            terminos = self._normalizar_texto(consulta).replace("@", " ").split()
            filtrados = []
            for usuario in self._usuarios:
                texto = " ".join(
                    str(usuario.get(campo) or "")
                    for campo in (
                        "id_usuario",
                        "nombre",
                        "ape_pat",
                        "ape_mat",
                        "usuario",
                        "rol",
                    )
                )
                normalizado = self._normalizar_texto(texto)
                if all(termino in normalizado for termino in terminos):
                    filtrados.append(usuario)

        self._renderizar_usuarios(filtrados, consulta)

    def limpiar_busqueda_usuarios(self, enfocar=True):
        if self._filtro_after_id is not None:
            try:
                self.after_cancel(self._filtro_after_id)
            except Exception:
                pass
            self._filtro_after_id = None
        self.entry_busqueda_usuarios.delete(0, "end")
        if self._datos_cargados:
            self._aplicar_filtro_usuarios()
        if enfocar:
            try:
                self.entry_busqueda_usuarios.focus_set()
            except Exception:
                pass

    def mostrar_usuarios(self, lista):
        nueva = list(lista or [])
        nueva.sort(key=lambda u: 0 if self._es_cuenta_actual(u) else 1)
        if self._datos_cargados and nueva == self._usuarios:
            return

        self._usuarios = nueva
        self._datos_cargados = True
        self._aplicar_filtro_usuarios()

    def _renderizar_usuarios(self, usuarios, consulta=""):
        for widget in self.scroll_usuarios.winfo_children():
            widget.destroy()

        total = len(self._usuarios)
        if consulta:
            self.lbl_resumen_busqueda.configure(
                text=(
                    f"{len(usuarios)} de {total} "
                    f"{'usuario' if total == 1 else 'usuarios'}"
                )
            )
            self.btn_limpiar_busqueda.grid()
        else:
            self.lbl_resumen_busqueda.configure(
                text=f"{total} {'usuario' if total == 1 else 'usuarios'}"
            )
            self.btn_limpiar_busqueda.grid_remove()

        if not self._usuarios:
            ctk.CTkLabel(
                self.scroll_usuarios,
                text="No hay usuarios registrados.",
                font=fuente(11),
                text_color=COLOR_TEXTO_SUAVE,
            ).pack(pady=20)
            return

        if not usuarios:
            vacio = ctk.CTkFrame(self.scroll_usuarios, fg_color="transparent")
            vacio.pack(fill="x", pady=(26, 10))
            ctk.CTkLabel(
                vacio,
                text="  Sin coincidencias",
                image=icono("search", 20, COLOR_TEXTO_SUAVE),
                compound="left",
                font=fuente_titulo(13),
                text_color=COLOR_TEXTO,
            ).pack()
            ctk.CTkLabel(
                vacio,
                text=f'No se encontró ningún usuario para "{consulta}".',
                font=fuente(10),
                text_color=COLOR_TEXTO_SUAVE,
                wraplength=360,
                justify="center",
            ).pack(pady=(6, 10))
            ctk.CTkButton(
                vacio,
                text="  Limpiar búsqueda",
                image=icono("x", 12, COLOR_PRIMARIO),
                compound="left",
                width=150,
                height=32,
                fg_color=COLOR_EDITAR_FONDO,
                hover_color="#DCE2CF",
                text_color=COLOR_PRIMARIO,
                font=fuente(10, "bold"),
                command=self.limpiar_busqueda_usuarios,
            ).pack()
            return

        for usuario in usuarios:
            self._crear_tarjeta_usuario(usuario)

    def _crear_tarjeta_usuario(self, usuario):
        es_cuenta_actual = self._es_cuenta_actual(usuario)
        card = crear_tarjeta_tinte(self.scroll_usuarios, "verde")
        card.pack(fill="x", pady=4, padx=2)
        card.grid_columnconfigure(2, weight=1)

        ctk.CTkFrame(
            card,
            width=3,
            height=1,
            corner_radius=2,
            fg_color=COLOR_PRIMARIO if es_cuenta_actual else "#C9D1BC",
        ).grid(row=0, column=0, rowspan=3, sticky="ns", padx=(10, 0), pady=10)

        inicial = (usuario.get("nombre") or "?").strip()[:1].upper() or "?"
        ctk.CTkLabel(
            card,
            text=inicial,
            width=34,
            height=34,
            corner_radius=17,
            fg_color=COLOR_EDITAR_FONDO,
            text_color=COLOR_PRIMARIO,
            font=fuente_titulo(13),
        ).grid(row=0, column=1, rowspan=2, sticky="w", padx=(10, 8), pady=(10, 0))

        nombre_completo = (
            f"{usuario['nombre']} {usuario['ape_pat']} {usuario['ape_mat'] or ''}"
        ).strip()
        ctk.CTkLabel(
            card,
            text=nombre_completo,
            font=fuente_titulo(13),
            text_color=COLOR_TITULO,
            anchor="w",
        ).grid(row=0, column=2, columnspan=2, sticky="w", pady=(10, 0))

        rol = usuario.get("rol") or "Docente"
        fondo_rol, texto_rol = COLOR_ROL.get(rol, ("#EFF1E8", COLOR_TEXTO_SUAVE))

        ctk.CTkLabel(
            card,
            text=f"  @{usuario['usuario']}   ·   ID {usuario['id_usuario']}",
            image=icono("user-round", 12, GRIS_OSCURO),
            compound="left",
            font=fuente_dato(10),
            text_color=COLOR_TEXTO_SUAVE,
            anchor="w",
        ).grid(row=1, column=2, columnspan=2, sticky="w", pady=(0, 2))

        footer = ctk.CTkFrame(card, fg_color="transparent")
        footer.grid(row=2, column=1, columnspan=3, sticky="ew", padx=(0, 12), pady=(2, 8))

        ctk.CTkLabel(
            footer,
            text=f" {rol} ",
            font=fuente_etiqueta(9),
            text_color=texto_rol,
            fg_color=fondo_rol,
            corner_radius=6,
            height=20,
        ).pack(side="left")

        if es_cuenta_actual:
            ctk.CTkLabel(
                footer,
                text="  Tu cuenta (activa)",
                image=icono("circle-check", 13, COLOR_PRIMARIO),
                compound="left",
                font=fuente_etiqueta(9),
                text_color=COLOR_PRIMARIO,
            ).pack(side="left", padx=(6, 0))

        if self.puede_eliminar and self.on_eliminar_usuario and not es_cuenta_actual:
            crear_boton_eliminar(
                footer,
                lambda uid=usuario["id_usuario"]: self.on_eliminar_usuario(uid),
            ).pack(side="right")

        if self.puede_editar and self.on_editar_usuario:
            crear_boton_editar(
                footer,
                lambda usr=usuario: self.on_editar_usuario(usr),
            ).pack(side="right", padx=(0, 6 if (self.puede_eliminar and self.on_eliminar_usuario and not es_cuenta_actual) else 0))