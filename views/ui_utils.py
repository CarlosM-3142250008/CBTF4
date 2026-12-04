"""Utilidades visuales y de formato compartidas por las vistas."""

import math
import tkinter as tk
import unicodedata
from datetime import date, datetime, time, timedelta

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

from views.icons import icono
from views.palette import (
    ACENTO,
    ACENTO_BORDE,
    ACENTO_HOVER,
    ACENTO_SUAVE,
    BORDE,
    ELIMINAR,
    ELIMINAR_BORDE,
    ELIMINAR_FONDO,
    ENLACE,
    FONDO,
    NUEVO,
    OLIVA,
    SUPERFICIE,
    TEXTO,
    TEXTO_INVERSO,
    TEXTO_PLACEHOLDER,
    TEXTO_SUAVE,
    TEXTO_TITULO,
    VERDE_PROFUNDO,
)
from views.typography import fuente_etiqueta, fuente_titulo


# Paleta institucional y colores de apoyo. Los nombres históricos se
# conservan para que las vistas existentes sigan funcionando sin cambios.
COLOR_PRIMARIO = ACENTO
COLOR_PRIMARIO_HOVER = ACENTO_HOVER
COLOR_SECUNDARIO = TEXTO_SUAVE
COLOR_SECUNDARIO_HOVER = "#4F5F49"
COLOR_FONDO = FONDO
COLOR_TARJETA = SUPERFICIE
COLOR_INPUT_BG = "#F2F4EC"
COLOR_INPUT_BORDER = "#DDE2D3"
COLOR_PLACEHOLDER = TEXTO_PLACEHOLDER
COLOR_NUEVO = NUEVO
COLOR_NUEVO_BORDE = NUEVO
COLOR_EDITAR = ACENTO
COLOR_EDITAR_FONDO = ACENTO_SUAVE
COLOR_EDITAR_BORDE = ACENTO_BORDE
COLOR_ELIMINAR = ELIMINAR
COLOR_ELIMINAR_FONDO = ELIMINAR_FONDO
COLOR_ELIMINAR_BORDE = ELIMINAR_BORDE
COLOR_ENLACE = ENLACE
COLOR_BORDE = BORDE
COLOR_CARD = "#F7F8F2"
COLOR_TEXTO_SUAVE = TEXTO_SUAVE
COLOR_TEXTO = TEXTO
COLOR_TITULO = TEXTO_TITULO

# Cada tipo de registro tiene su propio "cuerpo" visual: fondo tenue, borde
# y un acento que se usa en iconos, rieles y encabezados. Los nombres de los
# tonos se mantienen por compatibilidad, pero ahora son matices de la misma
# familia verde.
TONOS_TARJETA = {
    "verde": {
        "fondo": "#F7F8F2",
        "borde": "#E3E7D9",
        "acento": ACENTO,
        "suave": ACENTO_SUAVE,
    },
    "bronce": {
        "fondo": "#F7F6F0",
        "borde": "#E6E3D6",
        "acento": TEXTO_SUAVE,
        "suave": "#EDEEE3",
    },
    "azul": {
        "fondo": "#F5F7F1",
        "borde": "#DFE4D8",
        "acento": OLIVA,
        "suave": "#E9ECE1",
    },
    "neutro": {
        "fondo": "#F7F8F3",
        "borde": "#E4E7DB",
        "acento": TEXTO_SUAVE,
        "suave": "#EEF0E7",
    },
}

# Tiempo durante el cual un registro se considera "NUEVO"
HORAS_NUEVO = 24


def parse_fecha(valor):
    """Convierte datetime/date/str de PostgreSQL a datetime de Python."""
    if valor is None:
        return None
    if isinstance(valor, datetime):
        return valor
    if isinstance(valor, date):
        return datetime.combine(valor, time.min)

    texto = str(valor).strip()
    if not texto:
        return None

    try:
        return datetime.fromisoformat(texto)
    except ValueError:
        pass

    for formato in (
        "%Y-%m-%d %H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
    ):
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            continue
    return None


def formatear_fecha_hora(valor, incluir_hora=True):
    """Devuelve una fecha legible en formato mexicano (dd/mm/aaaa)."""
    fecha = parse_fecha(valor)
    if not fecha:
        return "—"
    if incluir_hora:
        return fecha.strftime("%d/%m/%Y · %H:%M")
    return fecha.strftime("%d/%m/%Y")


def es_reciente(valor, horas=HORAS_NUEVO):
    """Indica si la fecha de publicación está dentro de las últimas `horas`."""
    fecha = parse_fecha(valor)
    if not fecha:
        return False

    ahora = datetime.now(fecha.tzinfo) if fecha.tzinfo else datetime.now()
    diferencia = ahora - fecha
    return timedelta(0) <= diferencia <= timedelta(hours=horas)


def normalizar_texto(valor):
    """Convierte texto a minúsculas y elimina acentos para búsquedas amables."""
    texto = "" if valor is None else str(valor)
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(caracter for caracter in texto if not unicodedata.combining(caracter))
    return texto.casefold().strip()


def coincide_busqueda(consulta, *valores):
    """Comprueba si la consulta aparece en cualquiera de los valores indicados."""
    consulta_normalizada = normalizar_texto(consulta)
    if not consulta_normalizada:
        return True
    return any(
        consulta_normalizada in normalizar_texto(valor)
        for valor in valores
        if valor is not None
    )


def fecha_coincide(valor_registro, filtro):
    """Compara la fecha de un registro con el texto escrito en un filtro.

    - Un filtro vacío acepta cualquier fecha.
    - Un filtro con formato inválido no coincide con ningún registro.
    """
    filtro = (filtro or "").strip()
    if not filtro:
        return True

    fecha_filtro = parse_fecha(filtro)
    fecha_registro = parse_fecha(valor_registro)
    if not fecha_filtro or not fecha_registro:
        return False
    return fecha_filtro.date() == fecha_registro.date()


def limpiar_entry(entry):
    """Vacía un CTkEntry y reactiva su placeholder si tiene uno.

    `CTkEntry.delete()` no siempre restaura el texto de ayuda cuando el campo
    conserva el foco; reconfigurar el mismo placeholder fuerza su reactivación.
    """
    entry.delete(0, "end")
    placeholder = entry.cget("placeholder_text")
    if placeholder:
        entry.configure(placeholder_text=placeholder)


# ----------------------------------------------------------------------
# Sombras suaves
# ----------------------------------------------------------------------
# CustomTkinter no dibuja sombras nativas. Para dar profundidad sin salir
# del estilo de la app se genera una silueta difusa con Pillow y se coloca
# en un `tk.Label` hermano del widget, justo debajo de él. El label sigue
# el tamaño y la posición del widget cuando la ventana cambia de tamaño.

_CACHE_SOMBRAS = {}
_MAX_CACHE_SOMBRAS = 96


def _rgb_widget(widget, color):
    """Convierte cualquier color Tk a una tupla RGB de 8 bits."""
    try:
        rojo, verde, azul = widget.winfo_rgb(color)
        return (rojo // 257, verde // 257, azul // 257)
    except Exception:
        return None


def _resolver_fondo(widget):
    """Busca el primer color opaco en la cadena de padres del widget."""
    actual = widget.master
    while actual is not None:
        for opcion in ("fg_color", "bg"):
            try:
                color = actual.cget(opcion)
            except Exception:
                continue
            if isinstance(color, (tuple, list)):
                color = color[0] if color else None
            if not color or color == "transparent":
                continue
            rgb = _rgb_widget(widget, color)
            if rgb is not None:
                return color, rgb
        actual = actual.master

    rgb = _rgb_widget(widget, FONDO) or (244, 245, 238)
    return FONDO, rgb


def _parametros_difusion(margen, dx, dy):
    """Calcula el desenfoque y el relleno extra de la imagen de sombra.

    El lienzo debe ser lo bastante grande para que el degradado termine
    antes del borde; de lo contrario la sombra se recorta en seco.
    """
    desenfoque = max(2.0, margen * 0.6)
    relleno = margen + int(math.ceil(desenfoque * 3)) + max(abs(dx), abs(dy))
    return desenfoque, relleno


def _imagen_sombra(
    ancho,
    alto,
    radio,
    relleno,
    dx,
    dy,
    alpha,
    color_rgb,
    fondo_rgb,
    desenfoque,
):
    """Devuelve una imagen RGB con la sombra ya mezclada sobre el fondo."""
    clave = (
        ancho,
        alto,
        radio,
        relleno,
        dx,
        dy,
        alpha,
        color_rgb,
        fondo_rgb,
        desenfoque,
    )
    existente = _CACHE_SOMBRAS.get(clave)
    if existente is not None:
        return existente

    ancho_total = max(1, ancho + relleno * 2)
    alto_total = max(1, alto + relleno * 2)
    capa = Image.new("RGBA", (ancho_total, alto_total), (0, 0, 0, 0))

    radio = max(0, min(radio, min(ancho, alto) // 2))
    izquierda = relleno + dx
    arriba = relleno + dy
    dibujo = ImageDraw.Draw(capa)
    dibujo.rounded_rectangle(
        (izquierda, arriba, izquierda + ancho, arriba + alto),
        radius=radio,
        fill=color_rgb + (alpha,),
    )
    capa = capa.filter(ImageFilter.GaussianBlur(desenfoque))

    base = Image.new("RGBA", (ancho_total, alto_total), fondo_rgb + (255,))
    resultado = Image.alpha_composite(base, capa).convert("RGB")

    if len(_CACHE_SOMBRAS) >= _MAX_CACHE_SOMBRAS:
        _CACHE_SOMBRAS.pop(next(iter(_CACHE_SOMBRAS)))
    _CACHE_SOMBRAS[clave] = resultado
    return resultado


def _colocar_debajo(widget, etiqueta):
    """Coloca la sombra sobre el fondo del padre, pero debajo del widget."""
    padre = widget.master
    canvas_padre = getattr(padre, "_canvas", None)
    if canvas_padre is not None:
        try:
            # Por encima del lienzo de fondo y por debajo de las tarjetas.
            etiqueta.lift(canvas_padre)
            return
        except Exception:
            pass
    try:
        etiqueta.lower()
    except Exception:
        pass


def aplicar_sombra_suave(
    widget,
    radio=18,
    margen=12,
    dx=0,
    dy=4,
    intensidad=0.22,
    color=VERDE_PROFUNDO,
    fondo=None,
):
    """Añade una sombra difusa y discreta detrás de un widget ya creado.

    Se llama después de construir la tarjeta o el botón. La sombra se
    actualiza sola al redimensionar y desaparece cuando el widget se
    desmonta o se destruye. Es idempotente: llamarla dos veces no duplica
    el efecto.
    """
    if getattr(widget, "_sombra_suave", None) is not None:
        return widget

    estado = {
        "label": None,
        "photo": None,
        "after": None,
        "clave": None,
    }
    widget._sombra_suave = estado

    def _escala():
        try:
            escala = float(widget._get_widget_scaling())
            if escala > 0:
                return escala
        except Exception:
            pass
        try:
            return max(1.0, widget.winfo_fpixels("1i") / 96.0)
        except Exception:
            return 1.0

    def _programar():
        if estado["after"] is not None:
            try:
                widget.after_cancel(estado["after"])
            except Exception:
                pass
        estado["after"] = widget.after(25, _actualizar)

    def _actualizar():
        estado["after"] = None
        try:
            if not widget.winfo_exists() or not widget.winfo_ismapped():
                if estado["label"] is not None:
                    estado["label"].place_forget()
                return
        except Exception:
            return

        ancho = widget.winfo_width()
        alto = widget.winfo_height()
        if ancho <= 2 or alto <= 2:
            return

        if fondo:
            fondo_hex = fondo[0] if isinstance(fondo, (tuple, list)) else fondo
            fondo_rgb = _rgb_widget(widget, fondo_hex) or (244, 245, 238)
        else:
            fondo_hex, fondo_rgb = _resolver_fondo(widget)
        if isinstance(fondo_hex, (tuple, list)):
            fondo_hex = fondo_hex[0]

        color_rgb = _rgb_widget(widget, color) or (15, 31, 23)
        escala = _escala()
        radio_px = max(0, round(radio * escala))
        margen_px = max(2, round(margen * escala))
        dx_px = round(dx * escala)
        dy_px = round(dy * escala)
        alpha = max(0, min(255, round(255 * intensidad)))
        desenfoque_px, relleno_px = _parametros_difusion(
            margen_px, dx_px, dy_px
        )

        clave = (
            ancho,
            alto,
            radio_px,
            relleno_px,
            dx_px,
            dy_px,
            alpha,
            color_rgb,
            fondo_rgb,
            desenfoque_px,
        )
        if estado["clave"] != clave:
            estado["photo"] = ImageTk.PhotoImage(_imagen_sombra(*clave))
            estado["clave"] = clave

        etiqueta = estado["label"]
        if etiqueta is None:
            etiqueta = tk.Label(
                widget.master,
                bd=0,
                highlightthickness=0,
                padx=0,
                pady=0,
                bg=fondo_hex,
                image=estado["photo"],
            )
            estado["label"] = etiqueta
        else:
            etiqueta.configure(image=estado["photo"], bg=fondo_hex)

        etiqueta.place(
            x=widget.winfo_x() - relleno_px,
            y=widget.winfo_y() - relleno_px,
        )
        _colocar_debajo(widget, etiqueta)

    def _al_destruir(_evento=None):
        if estado["after"] is not None:
            try:
                widget.after_cancel(estado["after"])
            except Exception:
                pass
            estado["after"] = None
        etiqueta = estado["label"]
        estado["label"] = None
        if etiqueta is not None:
            try:
                etiqueta.destroy()
            except Exception:
                pass

    def _al_mapear(_evento=None):
        _programar()

    def _al_desmapear(_evento=None):
        etiqueta = estado["label"]
        if etiqueta is not None:
            try:
                etiqueta.place_forget()
            except Exception:
                pass

    try:
        tk.Misc.bind(widget, "<Configure>", lambda _e: _programar(), add="+")
        tk.Misc.bind(widget, "<Map>", _al_mapear, add="+")
        tk.Misc.bind(widget, "<Unmap>", _al_desmapear, add="+")
        tk.Misc.bind(widget, "<Destroy>", _al_destruir, add="+")
    except Exception:
        pass

    _programar()
    return widget


def redondear_ventana(ventana):
    """Aplica las esquinas redondeadas nativas de Windows 11 a una ventana.

    En sistemas que no lo admiten la llamada falla sin efectos y la ventana
    conserva su marco normal.
    """
    try:
        import ctypes

        ventana.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(ventana.winfo_id())
        if not hwnd:
            return
        preferencia = ctypes.c_int(2)  # DWMWCP_ROUND
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd,
            33,  # DWMWA_WINDOW_CORNER_PREFERENCE
            ctypes.byref(preferencia),
            ctypes.sizeof(preferencia),
        )
    except Exception:
        pass


def crear_badge(parent, texto, color=COLOR_NUEVO, text_color=TEXTO_INVERSO, ancho=None):
    """Etiqueta compacta y consistente para estados (NUEVO, tipo, categoría)."""
    if ancho is None:
        ancho = max(54, min(240, 20 + len(str(texto)) * 7))
    return ctk.CTkLabel(
        parent,
        text=texto,
        width=ancho,
        height=22,
        corner_radius=10,
        fg_color=color,
        text_color=text_color,
        font=fuente_etiqueta(9),
    )


def crear_boton_eliminar(parent, command):
    """Botón de eliminación discreto, solo visible para administradores."""
    return ctk.CTkButton(
        parent,
        text=" Eliminar",
        image=icono("trash-2", 14, COLOR_ELIMINAR),
        compound="left",
        width=100,
        height=28,
        corner_radius=10,
        fg_color="transparent",
        hover_color=COLOR_ELIMINAR_FONDO,
        border_width=0,
        border_color=COLOR_ELIMINAR_BORDE,
        text_color=COLOR_ELIMINAR,
        font=fuente_titulo(10),
        command=command,
    )


def crear_boton_editar(parent, command):
    """Botón de edición discreto, exclusivo del administrador."""
    return ctk.CTkButton(
        parent,
        text=" Editar",
        image=icono("square-pen", 14, COLOR_EDITAR),
        compound="left",
        width=100,
        height=28,
        corner_radius=10,
        fg_color="transparent",
        hover_color=COLOR_EDITAR_FONDO,
        border_width=0,
        border_color=COLOR_EDITAR_BORDE,
        text_color=COLOR_EDITAR,
        font=fuente_titulo(10),
        command=command,
    )


def crear_tarjeta_tinte(parent, tono="neutro", **kwargs):
    """Tarjeta con fondo tenue y borde sutil, sin sombra anidada.

    Las sombras se reservan para los paneles principales: al dibujarlas
    dentro de listas apretadas quedaban recortadas por los contenedores.
    """
    paleta = TONOS_TARJETA.get(tono, TONOS_TARJETA["neutro"])
    kwargs.setdefault("fg_color", paleta["fondo"])
    kwargs.setdefault("corner_radius", 16)
    kwargs.setdefault("border_width", 1)
    kwargs.setdefault("border_color", paleta["borde"])
    return ctk.CTkFrame(parent, **kwargs)


def paleta_tarjeta(tono="neutro"):
    """Devuelve los colores de un tipo de tarjeta (fondo, borde, acento)."""
    return TONOS_TARJETA.get(tono, TONOS_TARJETA["neutro"])


def crear_riel_acento(parent, tono="verde", **kwargs):
    """Riel vertical de 3 px que identifica el tipo de registro."""
    paleta = paleta_tarjeta(tono)
    kwargs.setdefault("width", 3)
    kwargs.setdefault("height", 1)
    kwargs.setdefault("corner_radius", 3)
    kwargs.setdefault("fg_color", paleta["acento"])
    return ctk.CTkFrame(parent, **kwargs)


def crear_encabezado_icono(parent, nombre_icono, titulo, subtitulo=None, tono="verde"):
    """Encabezado con icono tintado, título y subtítulo opcional."""
    paleta = paleta_tarjeta(tono)
    contenedor = ctk.CTkFrame(parent, fg_color="transparent")

    fila = ctk.CTkFrame(contenedor, fg_color="transparent")
    fila.pack(fill="x")

    ctk.CTkLabel(
        fila,
        text="",
        image=icono(nombre_icono, 20, paleta["acento"]),
        width=24,
    ).pack(side="left", padx=(0, 8))

    ctk.CTkLabel(
        fila,
        text=titulo,
        font=fuente_titulo(16),
        text_color=COLOR_TITULO,
        anchor="w",
    ).pack(side="left")

    if subtitulo:
        ctk.CTkLabel(
            contenedor,
            text=subtitulo,
            font=fuente_etiqueta(10),
            text_color=COLOR_TEXTO_SUAVE,
            anchor="w",
        ).pack(fill="x", padx=(32, 0), pady=(1, 0))

    return contenedor
