"""Icono de ventana compartido por toda la aplicación.

El logo institucional que se muestra dentro de la interfaz (``logo_CBTF.png``)
no se toca: este módulo solo aplica el emblema del águila a la barra de
título, a las ventanas emergentes y al icono de la barra de tareas.
"""

import ctypes
import os
import sys

from PIL import Image, ImageTk

APP_USER_MODEL_ID = "CBTF.No4.GestionAcademias"
_TAMANO_ICONO = 256

_icono_tk = None


def _base_dir():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ruta_icono_ventana(extension="ico"):
    return os.path.join(_base_dir(), "assets", f"icono_ventana.{extension}")


def configurar_icono_proceso():
    """Separa la app de ``python.exe`` en la barra de tareas de Windows.

    Sin un AppUserModelID propio, Windows agrupa la ventana con el intérprete
    de Python y muestra el icono del intérprete en lugar del de la app.
    """
    if os.name != "nt":
        return
    try:
        funcion = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID
        funcion.argtypes = [ctypes.c_wchar_p]
        funcion.restype = ctypes.c_long
        funcion(APP_USER_MODEL_ID)
    except Exception:
        pass


def _obtener_photoimage():
    """Carga el PNG una sola vez, cuadrado y a 256 px para la barra de tareas."""
    global _icono_tk
    if _icono_tk is not None:
        return _icono_tk

    ruta = ruta_icono_ventana("png")
    if not os.path.exists(ruta):
        return None

    try:
        imagen = Image.open(ruta).convert("RGBA")
        lado = max(imagen.size)
        lienzo = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
        lienzo.paste(
            imagen,
            ((lado - imagen.width) // 2, (lado - imagen.height) // 2),
        )
        lienzo = lienzo.resize((_TAMANO_ICONO, _TAMANO_ICONO), Image.LANCZOS)
        _icono_tk = ImageTk.PhotoImage(lienzo)
    except Exception:
        _icono_tk = None

    return _icono_tk


def aplicar_icono_ventana(ventana, predeterminado=False):
    """Aplica el emblema a una ventana de Tk/CustomTkinter.

    Con ``predeterminado=True`` queda también como icono de las ventanas
    emergentes que se creen después. La imagen se guarda en la propia ventana
    porque Tk no conserva una referencia a los ``PhotoImage``.
    """
    if ventana is None:
        return

    photo = _obtener_photoimage()
    if photo is not None:
        try:
            ventana.iconphoto(bool(predeterminado), photo)
        except Exception:
            pass
        ventana._icono_app_photo = photo

    # En Windows se aplica al final el ICO multi-tamaño: así la barra de
    # tareas y la barra de título reciben el tamaño nítido que necesitan.
    ruta_ico = ruta_icono_ventana("ico")
    if os.name == "nt" and os.path.exists(ruta_ico):
        try:
            if predeterminado:
                ventana.iconbitmap(default=ruta_ico)
            else:
                ventana.iconbitmap(ruta_ico)
        except Exception:
            pass
