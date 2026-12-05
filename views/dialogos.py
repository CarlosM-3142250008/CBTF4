"""Diálogos modales compartidos por la aplicación.

La confirmación de acciones destructivas se dibuja con CustomTkinter para
mantener el estilo de la app y, sobre todo, para controlar el bloqueo de la
ventana principal: el diálogo toma el foco, se coloca por encima y usa
``grab_set`` hasta que el usuario elige una opción.
"""

import customtkinter as ctk

from views.icono_app import aplicar_icono_ventana
from views.icons import icono
from views.palette import (
    ACENTO_SUAVE,
    ACENTO_SUAVE_HOVER,
    ELIMINAR,
    ELIMINAR_FONDO,
    FONDO,
    SUPERFICIE,
    TEXTO,
    TEXTO_INVERSO,
    TEXTO_SUAVE,
    TEXTO_TITULO,
)
from views.typography import fuente, fuente_display, fuente_titulo


def confirmar_eliminacion(
    parent,
    titulo,
    mensaje,
    texto_confirmar="Sí, eliminar",
    texto_cancelar="Cancelar",
):
    """Muestra una confirmación modal y devuelve True si se confirma.

    ``parent`` puede ser la vista o cualquier widget: el diálogo se centra
    sobre su ventana superior y bloquea el resto de la aplicación mientras
    está abierto. Cerrar la ventana o pulsar Escape equivale a cancelar.
    """
    root = parent.winfo_toplevel()
    dialogo = ctk.CTkToplevel(root)
    dialogo.title(titulo)
    dialogo.resizable(False, False)
    dialogo.configure(fg_color=FONDO)
    dialogo.transient(root)
    dialogo.attributes("-topmost", True)
    try:
        dialogo.attributes("-toolwindow", True)
    except Exception:
        pass
    aplicar_icono_ventana(dialogo)

    ancho, alto = 440, 250
    try:
        escala = root._get_window_scaling() or 1.0
    except Exception:
        escala = 1.0
    try:
        root.update_idletasks()
        ancho_fisico = round(ancho * escala)
        alto_fisico = round(alto * escala)
        x = root.winfo_rootx() + (root.winfo_width() - ancho_fisico) // 2
        y = root.winfo_rooty() + (root.winfo_height() - alto_fisico) // 2
        dialogo.geometry(
            f"{ancho}x{alto}+{max(0, x)}+{max(0, y)}"
        )
    except Exception:
        dialogo.geometry(f"{ancho}x{alto}")

    tarjeta = ctk.CTkFrame(
        dialogo,
        fg_color=SUPERFICIE,
        corner_radius=20,
        border_width=0,
    )
    tarjeta.pack(fill="both", expand=True, padx=12, pady=12)

    ctk.CTkLabel(
        tarjeta,
        text="",
        image=icono("trash-2", 22, ELIMINAR),
        fg_color=ELIMINAR_FONDO,
        corner_radius=18,
        width=46,
        height=46,
    ).pack(pady=(18, 8))

    ctk.CTkLabel(
        tarjeta,
        text=titulo,
        font=fuente_display(18, "bold"),
        text_color=TEXTO_TITULO,
    ).pack()

    ctk.CTkLabel(
        tarjeta,
        text=mensaje,
        font=fuente(11),
        text_color=TEXTO_SUAVE,
        wraplength=348,
        justify="center",
    ).pack(padx=24, pady=(7, 16))

    botones = ctk.CTkFrame(tarjeta, fg_color="transparent")
    botones.pack(pady=(0, 16))

    resultado = {"confirmado": False}
    cerrando = {"activo": False}

    def cerrar(confirmado=False):
        if cerrando["activo"]:
            return
        cerrando["activo"] = True
        resultado["confirmado"] = bool(confirmado)
        try:
            dialogo.grab_release()
        except Exception:
            pass
        try:
            dialogo.destroy()
        except Exception:
            pass
        try:
            root.focus_force()
        except Exception:
            pass

    btn_cancelar = ctk.CTkButton(
        botones,
        text=texto_cancelar,
        width=140,
        height=38,
        corner_radius=12,
        fg_color=ACENTO_SUAVE,
        hover_color=ACENTO_SUAVE_HOVER,
        text_color=TEXTO,
        font=fuente_titulo(11),
        command=lambda: cerrar(False),
    )
    btn_cancelar.pack(side="left", padx=(0, 8))

    btn_confirmar = ctk.CTkButton(
        botones,
        text=texto_confirmar,
        width=150,
        height=38,
        corner_radius=12,
        fg_color=ELIMINAR,
        hover_color="#7A3F38",
        text_color=TEXTO_INVERSO,
        font=fuente_titulo(11),
        command=lambda: cerrar(True),
    )
    btn_confirmar.pack(side="left")

    dialogo.protocol("WM_DELETE_WINDOW", lambda: cerrar(False))
    dialogo.bind("<Escape>", lambda _evento: cerrar(False))

    def presentar(intentos=0):
        if not dialogo.winfo_exists():
            return
        try:
            dialogo.grab_set()
        except Exception:
            # En algunas configuraciones la ventana tarda un instante en
            # estar visible; se reintenta antes de rendirse.
            if intentos < 6:
                dialogo.after(50, lambda: presentar(intentos + 1))
            return
        try:
            dialogo.lift()
            dialogo.focus_force()
        except Exception:
            pass
        # El foco inicial queda en Cancelar para que Enter no borre por error.
        try:
            btn_cancelar.focus_set()
        except Exception:
            pass

    dialogo.after(60, presentar)
    try:
        dialogo.wait_window()
    except Exception:
        pass
    return resultado["confirmado"]
