"""Gestión de usuarios: alta, edición de cuentas y directorio del sistema."""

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
    aplicar_sombra_suave,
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
        self.on_eliminar_usuario = None
        self.on_editar_usuario = None
        self.on_cancelar_edicion = None

        self.id_usuario_actual = None
        self.usuario_actual = None

        self._en_edicion = False
        self._usuarios = []
        self._datos_cargados = False

        self._crear_formulario()
        self._crear_directorio()

    def _crear_formulario(self):
        paleta = paleta_tarjeta("bronce")
        self.frame_form = ctk.CTkFrame(self, fg_color="white", corner_radius=20)
        self.frame_form.grid(row=0, column=0, padx=(0, 8), pady=0, sticky="new")
        aplicar_sombra_suave(
            self.frame_form, radio=20, margen=12, dy=4, intensidad=0.20
        )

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
            text="Completa los datos para crear una cuenta.",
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
        self.entry_password = campo("••••••••", 4, 0, "CONTRASEÑA", show="•")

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
        aplicar_sombra_suave(
            self.btn_guardar, radio=14, margen=6, dy=2, intensidad=0.20
        )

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

    def _crear_directorio(self):
        paleta = paleta_tarjeta("verde")
        self.frame_lista = ctk.CTkFrame(self, fg_color="white", corner_radius=20)
        self.frame_lista.grid(row=0, column=1, padx=(8, 0), pady=0, sticky="nsew")
        aplicar_sombra_suave(
            self.frame_lista, radio=20, margen=12, dy=4, intensidad=0.20
        )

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

        self.scroll_usuarios = ctk.CTkScrollableFrame(
            self.frame_lista, fg_color="transparent"
        )
        self.scroll_usuarios.pack(fill="both", expand=True, padx=15, pady=(0, 15))

    def _cancelar_edicion(self):
        if callable(self.on_cancelar_edicion):
            self.on_cancelar_edicion()
        else:
            self.salir_modo_edicion()

    def enfocar_formulario(self):
        """Lleva el foco al formulario sin recargar sus datos."""
        try:
            self.entry_nombre.focus_set()
        except Exception:
            pass

    def cargar_datos_edicion(self, usuario):
        """Precarga el formulario con los datos de un usuario para corregirlo."""
        if not usuario:
            return

        self._en_edicion = True
        self.lbl_subtitulo_form.configure(text="EDICIÓN DE USUARIO")
        self.lbl_titulo_form.configure(
            text="  Editar Usuario",
            image=icono("square-pen", 19, COLOR_PRIMARIO),
        )
        self.lbl_desc_form.configure(
            text="Corrige datos o rol. Deja contraseña vacía para conservar la actual."
        )
        self.entry_password.configure(placeholder_text="Nueva contraseña (opcional)")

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
        """Devuelve el formulario al estado de alta de nuevo usuario."""
        paleta = paleta_tarjeta("bronce")
        self._en_edicion = False
        self.lbl_subtitulo_form.configure(text="ALTA DE USUARIO")
        self.lbl_titulo_form.configure(
            text="  Registrar Nuevo Usuario",
            image=icono("user-plus", 19, COLOR_PRIMARIO),
        )
        self.lbl_desc_form.configure(
            text="Completa los datos para crear una cuenta."
        )
        self.entry_password.configure(placeholder_text="••••••••")

        self.btn_guardar.configure(
            text="  Crear usuario",
            image=icono("plus", 16, TEXTO_INVERSO),
            fg_color=COLOR_PRIMARIO,
            hover_color=COLOR_PRIMARIO_HOVER,
        )
        self.btn_cancelar_edicion.grid_remove()
        self.limpiar_formulario()

    def obtener_datos_formulario(self):
        return {
            "nombre": self.entry_nombre.get().strip(),
            "ape_pat": self.entry_ape_pat.get().strip(),
            "ape_mat": self.entry_ape_mat.get().strip(),
            "usuario": self.entry_usuario.get().strip(),
            "password": self.entry_password.get().strip(),
            "rol": self.combo_rol.get(),
        }

    def limpiar_formulario(self):
        self.entry_nombre.delete(0, "end")
        self.entry_ape_pat.delete(0, "end")
        self.entry_ape_mat.delete(0, "end")
        self.entry_usuario.delete(0, "end")
        self.entry_password.delete(0, "end")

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

    def mostrar_usuarios(self, lista):
        nueva = list(lista or [])
        if self._datos_cargados and nueva == self._usuarios:
            return

        self._usuarios = nueva
        self._datos_cargados = True

        for widget in self.scroll_usuarios.winfo_children():
            widget.destroy()

        if not nueva:
            ctk.CTkLabel(
                self.scroll_usuarios,
                text="No hay usuarios registrados.",
                font=fuente(11),
                text_color=COLOR_TEXTO_SUAVE,
            ).pack(pady=20)
            return

        for usuario in nueva:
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
            corner_radius=8,
            height=20,
        ).pack(side="left")

        if es_cuenta_actual:
            ctk.CTkLabel(
                footer,
                text="  Tu cuenta (sesión activa)",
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