import os
import math
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageOps

from models.rutas_app import carpeta_recursos
from views.icono_app import aplicar_icono_ventana, configurar_icono_proceso
from views.icons import icono
from views.loading_spinner import OverlayCarga
from views.typography import (
    fuente,
    fuente_display,
    fuente_etiqueta,
    fuente_titulo,
)


class LoginView(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Alas")
        self.geometry("960x560")
        self.resizable(False, False)

        self.center_window(960, 560)

        self.base_dir = str(carpeta_recursos())
        self._configurar_icono_ventana()

        self.COLOR_BG_RIGHT = "#0F1F17"
        self.COLOR_CARD_BG = "#1E3A2E"
        self.COLOR_ACCENT = "#C7CBB8"
        self.COLOR_ACCENT_HOVER = "#D8DBC9"
        self.COLOR_TEXT_MAIN = "#F5F6EF"
        self.COLOR_TEXT_MUTED = "#A7B29E"
        self.COLOR_FOCO_NARANJA = "#E7A05A"
        self.COLOR_FOCO_NARANJA_CLARO = "#F3BE82"
        self.COLOR_FOCO_NARANJA_INICIO = "#A86228"
        self.COLOR_BORDER_FOCUS = self.COLOR_FOCO_NARANJA
        self.COLOR_INPUT_BG = "#0F1F17"
        self.COLOR_INPUT_FOCUS = "#3A2814"
        self.COLOR_INPUT_BORDER = "#2C4638"
        self.COLOR_PLACEHOLDER = "#8C9A85"
        self.COLOR_PLACEHOLDER_FOCUS = "#F0C69A"
        self.COLOR_ERROR = "#E8B4AC"

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1, minsize=480)
        self.grid_columnconfigure(1, weight=1, minsize=480)

        self.frame_left = ctk.CTkFrame(self, corner_radius=0, fg_color=self.COLOR_BG_RIGHT)
        self.frame_left.grid(row=0, column=0, sticky="nsew")
        self.crear_imagen_entrada()

        self.frame_right = ctk.CTkFrame(self, corner_radius=0, fg_color=self.COLOR_BG_RIGHT)
        self.frame_right.grid(row=0, column=1, sticky="nsew")

        self.card_frame = ctk.CTkFrame(
            self.frame_right,
            fg_color=self.COLOR_CARD_BG,
            corner_radius=26,
            border_width=1,
            border_color=self.COLOR_INPUT_BORDER,
            width=360,
            height=470
        )

        self.card_frame.place(relx=0.535, rely=0.515, anchor="center")

        self.construir_formulario()

        self.after(80, self.animar_entrada_lateral)
        self.after(240, self.enfocar_entrada)

    def _configurar_icono_ventana(self):
        configurar_icono_proceso()
        aplicar_icono_ventana(self, predeterminado=True)

    def center_window(self, width, height):
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        try:
            escala = self._get_window_scaling()
        except Exception:
            escala = 1.0
        escala = escala or 1.0
        ancho_fisico = round(width * escala)
        alto_fisico = round(height * escala)
        x = max(0, (screen_width - ancho_fisico) // 2)
        y = max(0, (screen_height - alto_fisico) // 2 - 30)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def crear_imagen_entrada(self):
        try:
            ruta_entrada = os.path.join(self.base_dir, "assets", "entrada.jpeg")
            if not os.path.exists(ruta_entrada):
                raise FileNotFoundError("Archivo de imagen no encontrado")

            img_pil = Image.open(ruta_entrada)
            img_fit = ImageOps.fit(img_pil, (480, 560), Image.Resampling.LANCZOS)

            self.entrada_img = ctk.CTkImage(
                light_image=img_fit,
                dark_image=img_fit,
                size=(480, 560)
            )

            lbl_entrada = ctk.CTkLabel(
                self.frame_left,
                image=self.entrada_img,
                text="",
                fg_color="transparent"
            )
            lbl_entrada.place(x=0, y=0, relwidth=1.0, relheight=1.0)

        except Exception:
            lbl_fallback = ctk.CTkLabel(
                self.frame_left,
                text="Alas",
                font=fuente_display(22, "bold"),
                text_color=self.COLOR_TEXT_MUTED
            )
            lbl_fallback.place(relx=0.5, rely=0.5, anchor="center")

    def construir_formulario(self):
        self.form_inner = ctk.CTkFrame(self.card_frame, fg_color="transparent")
        self.form_inner.pack(fill="both", expand=True, padx=25, pady=25)

        self.crear_logo()

        ctk.CTkLabel(
            self.form_inner,
            text="ALAS",
            font=fuente_etiqueta(8),
            text_color=self.COLOR_ACCENT,
        ).pack(pady=(0, 4))

        self.lbl_titulo = ctk.CTkLabel(
            self.form_inner,
            text="¡Bienvenido!",
            font=fuente_display(26, "bold"),
            text_color=self.COLOR_TEXT_MAIN
        )
        self.lbl_titulo.pack(pady=(0, 2))

        self.lbl_subtitulo = ctk.CTkLabel(
            self.form_inner,
            text="Inicia sesión para continuar",
            font=fuente(11),
            text_color=self.COLOR_TEXT_MUTED
        )
        self.lbl_subtitulo.pack(pady=(0, 14))

        self.entry_usuario = ctk.CTkEntry(
            self.form_inner,
            placeholder_text="Usuario o Correo",
            width=290,
            height=44,
            corner_radius=14,
            fg_color=self.COLOR_INPUT_BG,
            text_color=self.COLOR_TEXT_MAIN,
            placeholder_text_color=self.COLOR_PLACEHOLDER,
            border_width=0,
            border_color=self.COLOR_INPUT_BORDER,
            font=fuente(12)
        )
        self.entry_usuario.pack(pady=7)
        self.setup_focus_effects(self.entry_usuario)
        self.entry_usuario.bind(
            "<KeyRelease>", lambda event: self.limpiar_error(), add="+"
        )

        password_container = ctk.CTkFrame(self.form_inner, fg_color="transparent")
        password_container.pack(pady=7)

        self.entry_password = ctk.CTkEntry(
            password_container,
            placeholder_text="Contraseña",
            show="•",
            width=238,
            height=44,
            corner_radius=14,
            fg_color=self.COLOR_INPUT_BG,
            text_color=self.COLOR_TEXT_MAIN,
            placeholder_text_color=self.COLOR_PLACEHOLDER,
            border_width=0,
            border_color=self.COLOR_INPUT_BORDER,
            font=fuente(12)
        )
        self.entry_password.pack(side="left", padx=(0, 6))
        self.setup_focus_effects(self.entry_password)
        self.entry_password.bind(
            "<KeyRelease>", lambda event: self.limpiar_error(), add="+"
        )

        self._ojo_normal = icono("eye", 18, self.COLOR_TEXT_MUTED)
        self._ojo_activo = icono("eye", 18, self.COLOR_ACCENT)
        self.btn_ver_password = ctk.CTkButton(
            password_container,
            text="",
            image=self._ojo_normal,
            width=44,
            height=44,
            corner_radius=14,
            fg_color=self.COLOR_INPUT_BG,
            hover_color=self.COLOR_INPUT_FOCUS,
            text_color=self.COLOR_TEXT_MUTED,
        )
        self.btn_ver_password.pack(side="left")

        self.btn_ver_password.bind("<ButtonPress-1>", self.mostrar_password)
        self.btn_ver_password.bind("<ButtonRelease-1>", self.ocultar_password)

        self.lbl_olvide = ctk.CTkLabel(
            self.form_inner,
            text="¿Olvidaste tu contraseña?",
            font=fuente(11, "underline"),
            text_color=self.COLOR_TEXT_MUTED,
            cursor="hand2"
        )
        self.lbl_olvide.pack(pady=(3, 12))
        self.lbl_olvide.bind("<Enter>", lambda e: self.lbl_olvide.configure(text_color=self.COLOR_ACCENT))
        self.lbl_olvide.bind("<Leave>", lambda e: self.lbl_olvide.configure(text_color=self.COLOR_TEXT_MUTED))
        self.lbl_olvide.bind("<Button-1>", self.abrir_aviso_recuperacion)

        self.btn_login = ctk.CTkButton(
            self.form_inner,
            text="  Iniciar sesión",
            image=icono("log-in", 16, self.COLOR_BG_RIGHT),
            compound="left",
            width=290,
            height=46,
            corner_radius=14,
            fg_color=self.COLOR_ACCENT,
            hover_color=self.COLOR_ACCENT_HOVER,
            text_color=self.COLOR_BG_RIGHT,
            font=fuente_titulo(12),
            cursor="hand2"
        )
        self.btn_login.pack(pady=(0, 6))

        self.lbl_error = ctk.CTkLabel(
            self.form_inner,
            text="",
            image=icono("triangle-alert", 13, self.COLOR_ERROR),
            compound="left",
            font=fuente(10),
            text_color=self.COLOR_ERROR,
            wraplength=290,
            justify="center",
        )

        self.overlay_carga = OverlayCarga(
            self.card_frame,
            color_fondo=self.COLOR_CARD_BG,
            color_pista=self.COLOR_INPUT_BORDER,
            color_arco=self.COLOR_ACCENT,
            # El fondo exterior evita que las esquinas se vean cuadradas
            # sobre la tarjeta redondeada del formulario.
            bg_color=self.COLOR_BG_RIGHT,
            border_width=1,
            border_color=self.COLOR_INPUT_BORDER,
            corner_radius=26,
            texto="Validando credenciales",
            subtitulo="Verificando tus datos de acceso",
        )

    def mostrar_carga(self):
        self.limpiar_error()
        self.btn_login.configure(state="disabled")
        self.overlay_carga.iniciar()

    def ocultar_carga(self):
        self.overlay_carga.detener()
        self.btn_login.configure(state="normal")

    def mostrar_error_auth(self, mensaje):
        self.lbl_error.configure(text=f"  {mensaje}")
        if not self.lbl_error.winfo_manager():
            self.lbl_error.pack(pady=(6, 0))

    def limpiar_error(self):
        if self.lbl_error.cget("text"):
            self.lbl_error.configure(text="")
        if self.lbl_error.winfo_manager():
            self.lbl_error.pack_forget()

    def mostrar_password(self, event):
        self.entry_password.configure(show="")
        self.btn_ver_password.configure(image=self._ojo_activo)

    def ocultar_password(self, event):
        self.entry_password.configure(show="•")
        self.btn_ver_password.configure(image=self._ojo_normal)

    def _preparar_logo_circular(self, ruta_logo, tamano=106, grosor_borde=3):
        factor = 4
        size_px = tamano * factor
        borde_px = max(1, grosor_borde * factor)
        margen_aro = 2 * factor
        separacion_aro = 3 * factor

        img_base = Image.open(ruta_logo).convert("RGBA")

        lienzo = Image.new("RGBA", (size_px, size_px), (0, 0, 0, 0))
        dibujo = ImageDraw.Draw(lienzo)

        centro = size_px / 2
        radio_aro_ext = (size_px / 2) - margen_aro
        radio_relleno = radio_aro_ext - borde_px - separacion_aro

        dibujo.ellipse(
            (
                centro - radio_relleno,
                centro - radio_relleno,
                centro + radio_relleno,
                centro + radio_relleno,
            ),
            fill=(255, 255, 255, 255),
        )

        dibujo.ellipse(
            (
                centro - radio_aro_ext,
                centro - radio_aro_ext,
                centro + radio_aro_ext,
                centro + radio_aro_ext,
            ),
            outline=(255, 255, 255, 255),
            width=borde_px,
        )

        lado_escudo = int(radio_relleno * 1.92)
        img_escudo = ImageOps.contain(
            img_base, (lado_escudo, lado_escudo), Image.Resampling.LANCZOS
        )

        pos_x = int(round((size_px - img_escudo.width) / 2))
        pos_y = int(round((size_px - img_escudo.height) / 2))
        lienzo.paste(img_escudo, (pos_x, pos_y), img_escudo)

        return lienzo.resize((tamano, tamano), Image.Resampling.LANCZOS)

    def crear_logo(self):
        try:
            ruta_logo = os.path.join(self.base_dir, "assets", "logo_CBTF.png")
            if not os.path.exists(ruta_logo):
                raise FileNotFoundError("Logo no encontrado")

            img_circular = self._preparar_logo_circular(
                ruta_logo, tamano=106, grosor_borde=3
            )
            self.logo_img = ctk.CTkImage(
                light_image=img_circular,
                dark_image=img_circular,
                size=(106, 106),
            )

            lbl_logo = ctk.CTkLabel(
                self.form_inner,
                image=self.logo_img,
                text="",
                fg_color=self.COLOR_CARD_BG,
            )
            lbl_logo.pack(pady=(0, 4))
        except Exception:
            lbl_logo = ctk.CTkLabel(
                self.form_inner,
                text="  Alas",
                image=icono("trees", 22, self.COLOR_ACCENT),
                compound="left",
                font=fuente_display(19, "bold"),
                text_color=self.COLOR_ACCENT,
            )
            lbl_logo.pack(pady=(0, 15))

    @staticmethod
    def _mezclar_colores(color_a, color_b, proporcion):
        """Interpola dos colores hexadecimales para animar el borde."""
        canales_a = [int(color_a[i:i + 2], 16) for i in (1, 3, 5)]
        canales_b = [int(color_b[i:i + 2], 16) for i in (1, 3, 5)]
        return "#%02X%02X%02X" % tuple(
            round(a + (b - a) * proporcion)
            for a, b in zip(canales_a, canales_b)
        )

    def _animar_borde_foco(self, entry_widget, token, paso=0, pasos=7):
        """Enciende el borde naranja con una transición breve y suave."""
        if getattr(entry_widget, "_foco_token", None) != token:
            return
        try:
            if not entry_widget.winfo_exists():
                return
            avance = paso / pasos
            suavizado = 1 - (1 - avance) ** 3
            entry_widget.configure(
                border_color=self._mezclar_colores(
                    self.COLOR_FOCO_NARANJA_INICIO,
                    self.COLOR_FOCO_NARANJA_CLARO,
                    suavizado,
                )
            )
        except Exception:
            return

        if paso < pasos:
            entry_widget._foco_after = self.after(
                18,
                lambda: self._animar_borde_foco(
                    entry_widget, token, paso + 1, pasos
                ),
            )

    def setup_focus_effects(self, entry_widget):
        def cancelar_animacion():
            pendiente = getattr(entry_widget, "_foco_after", None)
            if pendiente is not None:
                try:
                    self.after_cancel(pendiente)
                except Exception:
                    pass
                entry_widget._foco_after = None

        def on_focus_in(event):
            token = getattr(entry_widget, "_foco_token", 0) + 1
            entry_widget._foco_token = token
            cancelar_animacion()
            entry_widget.configure(
                border_width=2,
                border_color=self.COLOR_FOCO_NARANJA_INICIO,
                fg_color=self.COLOR_INPUT_FOCUS,
                placeholder_text_color=self.COLOR_PLACEHOLDER_FOCUS,
            )
            self._animar_borde_foco(entry_widget, token)

        def on_focus_out(event):
            entry_widget._foco_token = getattr(entry_widget, "_foco_token", 0) + 1
            cancelar_animacion()
            entry_widget.configure(
                border_width=0,
                border_color=self.COLOR_INPUT_BORDER,
                fg_color=self.COLOR_INPUT_BG,
                placeholder_text_color=self.COLOR_PLACEHOLDER,
            )

        entry_widget.bind("<FocusIn>", on_focus_in)
        entry_widget.bind("<FocusOut>", on_focus_out)

    def enfocar_entrada(self):
        try:
            if self.entry_usuario.get().strip():
                self.entry_password.focus_set()
            else:
                self.entry_usuario.focus_set()
        except Exception:
            pass

    def abrir_aviso_recuperacion(self, evento=None):
        existente = getattr(self, "_popup_recuperacion", None)
        if existente is not None and existente.winfo_exists():
            existente.lift()
            existente.focus_force()
            return "break"

        popup = ctk.CTkToplevel(self)
        popup.title("Alas")
        popup.resizable(False, False)
        popup.configure(fg_color=self.COLOR_BG_RIGHT)
        popup.transient(self)
        popup.attributes("-topmost", True)
        try:
            popup.attributes("-toolwindow", True)
        except Exception:
            pass
        aplicar_icono_ventana(popup)

        ancho, alto = 430, 244
        self.update_idletasks()
        try:
            escala = self._get_window_scaling() or 1.0
        except Exception:
            escala = 1.0
        ancho_fisico = round(ancho * escala)
        alto_fisico = round(alto * escala)
        x = self.winfo_rootx() + (self.winfo_width() - ancho_fisico) // 2
        y = self.winfo_rooty() + (self.winfo_height() - alto_fisico) // 2
        popup.geometry(
            f"{ancho}x{alto}+{max(0, x)}+{max(0, y)}"
        )

        tarjeta = ctk.CTkFrame(
            popup,
            fg_color=self.COLOR_CARD_BG,
            corner_radius=22,
            border_width=1,
            border_color=self.COLOR_INPUT_BORDER,
        )
        tarjeta.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(
            tarjeta,
            text="",
            image=icono("lock-keyhole", 24, self.COLOR_ACCENT),
        ).pack(pady=(18, 7))

        ctk.CTkLabel(
            tarjeta,
            text="Recuperar contraseña",
            font=fuente_display(17, "bold"),
            text_color=self.COLOR_TEXT_MAIN,
        ).pack()

        ctk.CTkLabel(
            tarjeta,
            text=(
                "Contactate con el/la jefe de academia\n"
                "para reestablecer tu contrasena"
            ),
            font=fuente(11),
            text_color=self.COLOR_TEXT_MUTED,
            wraplength=352,
            justify="center",
        ).pack(padx=20, pady=(8, 16))

        def cerrar():
            self._popup_recuperacion = None
            try:
                popup.grab_release()
            except Exception:
                pass
            popup.destroy()
            self.after(40, self.enfocar_entrada)

        btn_entendido = ctk.CTkButton(
            tarjeta,
            text="Entendido",
            width=132,
            height=38,
            corner_radius=12,
            fg_color=self.COLOR_ACCENT,
            hover_color=self.COLOR_ACCENT_HOVER,
            text_color=self.COLOR_BG_RIGHT,
            font=fuente_titulo(11),
            command=cerrar,
        )
        btn_entendido.pack(pady=(0, 16))

        popup.protocol("WM_DELETE_WINDOW", cerrar)
        popup.bind("<Escape>", lambda event: cerrar())
        self._popup_recuperacion = popup

        def presentar():
            if not popup.winfo_exists():
                return
            popup.grab_set()
            popup.lift()
            popup.focus_force()
            btn_entendido.focus_set()

        popup.after(80, presentar)
        return "break"

    def animar_entrada_lateral(self):
        start_x, start_y = 0.535, 0.515
        target_x, target_y = 0.5, 0.5
        steps = 24

        def step(i):
            if i > steps:
                return
            progress = i / steps
            eased = 1 - math.pow(1 - progress, 3)
            current_x = start_x + (target_x - start_x) * eased
            current_y = start_y + (target_y - start_y) * eased

            self.card_frame.place(relx=current_x, rely=current_y, anchor="center")
            if i < steps:
                self.after(16, lambda: step(i + 1))
            else:
                self.card_frame.place(relx=target_x, rely=target_y, anchor="center")

        step(1)


if __name__ == "__main__":
    app = LoginView()
    app.mainloop()