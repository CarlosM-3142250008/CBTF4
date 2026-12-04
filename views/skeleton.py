"""Esqueletos de carga animados para listas y tablas.

CustomTkinter no incluye un componente de skeleton, así que se construyen
con frames redondeados que laten entre un tono base y uno más claro. La
animación se detiene y se destruye en cuanto llegan los datos reales.
"""

import math
import time

import customtkinter as ctk


TONOS = {
    "verde": ("#F7F8F2", "#E9EDE0", "#F2F4EC", "#E3E7D9"),
    "bronce": ("#F7F6F0", "#E6E3D6", "#F1F0E8", "#E1E4D6"),
    "neutro": ("#F8F9F3", "#E8EBDF", "#F2F4EC", "#E4E7DB"),
    "azul": ("#F5F7F1", "#E9ECE1", "#F2F4EC", "#DFE4D8"),
}


def _hex_a_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[indice:indice + 2], 16) for indice in (0, 2, 4))


def _rgb_a_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(
        *(max(0, min(255, int(round(canal)))) for canal in rgb)
    )


def _mezclar(color_a, color_b, t):
    a = _hex_a_rgb(color_a)
    b = _hex_a_rgb(color_b)
    return _rgb_a_hex(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))


class _AnimacionEsqueleto:
    """Cronómetro compartido por todos los bloques de un esqueleto."""

    def __init__(self, propietario):
        self._propietario = propietario
        self._id = None
        self._activo = False
        self._inicio = 0.0

    def iniciar(self):
        if self._activo:
            return
        self._activo = True
        self._inicio = time.perf_counter()
        # El primer pulso se dibuja en el siguiente ciclo para no bloquear
        # la construcción de la pantalla que acaba de crear el esqueleto.
        self._id = self._propietario.after(0, self._paso)

    def detener(self):
        self._activo = False
        if self._id is not None:
            try:
                self._propietario.after_cancel(self._id)
            except Exception:
                pass
            self._id = None

    def _paso(self):
        self._id = None
        if not self._activo:
            return
        try:
            if not self._propietario.winfo_exists():
                return
        except Exception:
            return
        self._propietario._animar_esqueleto(time.perf_counter() - self._inicio)
        self._id = self._propietario.after(55, self._paso)


class _BaseEsqueleto(ctk.CTkFrame):
    def __init__(self, parent, tono="neutro", **kwargs):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(parent, **kwargs)
        self._fondo, self._base, self._brillo, self._borde = TONOS.get(
            tono, TONOS["neutro"]
        )
        self._barras = []
        self._animacion = _AnimacionEsqueleto(self)

    def _barra(self, parent, **kwargs):
        kwargs.setdefault("corner_radius", 6)
        kwargs.setdefault("fg_color", self._base)
        barra = ctk.CTkFrame(parent, **kwargs)
        self._barras.append(barra)
        return barra

    def iniciar(self):
        self._animacion.iniciar()

    def detener(self):
        self._animacion.detener()

    def destroy(self):
        self.detener()
        super().destroy()

    def _animar_esqueleto(self, transcurrido):
        if not self._barras:
            return
        for indice, barra in enumerate(self._barras):
            fase = indice * 0.42
            pulso = (math.sin(transcurrido * 3.1 + fase) + 1.0) / 2.0
            color = _mezclar(self._base, self._brillo, 0.25 + pulso * 0.75)
            try:
                barra.configure(fg_color=color)
            except Exception:
                continue


class SkeletonLista(_BaseEsqueleto):
    """Varias tarjetas fantasma con la silueta de un aviso o material."""

    def __init__(self, parent, filas=3, tono="neutro", compacto=False, **kwargs):
        super().__init__(parent, tono=tono, **kwargs)
        self.pack(fill="x", padx=1, pady=(2, 6))

        alto = 88 if compacto else 112
        for indice in range(max(1, filas)):
            tarjeta = ctk.CTkFrame(
                self,
                height=alto,
                corner_radius=18,
                fg_color=self._fondo,
                border_width=1,
                border_color=self._borde,
            )
            tarjeta.pack(fill="x", pady=5)
            tarjeta.pack_propagate(False)

            self._barra(
                tarjeta, width=34, height=34, corner_radius=14
            ).place(x=14, y=14)
            self._barra(tarjeta, height=11).place(x=58, y=19, relwidth=0.46)
            self._barra(
                tarjeta, width=52, height=18, corner_radius=10
            ).place(relx=0.88, y=16)
            self._barra(tarjeta, height=8).place(x=58, y=42, relwidth=0.62)
            self._barra(tarjeta, height=8).place(x=58, y=58, relwidth=0.46)

            if not compacto:
                self._barra(tarjeta, height=8).place(
                    x=14, y=80, relwidth=0.84
                )
                self._barra(tarjeta, height=8).place(
                    x=14, y=94, relwidth=0.63
                )

        self.iniciar()


class SkeletonTabla(_BaseEsqueleto):
    """Filas fantasma para el pase de lista de asistencia."""

    def __init__(self, parent, filas=5, tono="azul", **kwargs):
        super().__init__(parent, tono=tono, **kwargs)
        self.pack(fill="x", padx=10, pady=8)

        for indice in range(max(1, filas)):
            fila = ctk.CTkFrame(
                self,
                height=54,
                corner_radius=14,
                fg_color=self._fondo,
                border_width=1,
                border_color=self._borde,
            )
            fila.pack(fill="x", pady=4)
            fila.pack_propagate(False)

            self._barra(
                fila, width=30, height=30, corner_radius=15
            ).place(x=14, y=12)
            self._barra(fila, height=10).place(x=54, y=22, relwidth=0.28)
            self._barra(
                fila, height=28, corner_radius=12
            ).place(relx=0.52, y=13, relwidth=0.44)

        self.iniciar()


class SkeletonBloque(_BaseEsqueleto):
    """Bloque suelto para valores que todavía no han llegado."""

    def __init__(self, parent, ancho=90, alto=14, tono="neutro", **kwargs):
        super().__init__(parent, tono=tono, **kwargs)
        self._barra(self, width=ancho, height=alto, corner_radius=alto // 2).pack()
        self.iniciar()


class SkeletonSeccion(_BaseEsqueleto):
    """Esqueleto de página completa con la silueta de cada apartado.

    Se muestra al entrar por primera vez a un módulo, mientras se construye
    la vista real. Las tarjetas, los radios y los tonos siguen el mismo
    lenguaje visual que el resto de la interfaz.
    """

    TONOS_SECCION = {
        "dashboard": "verde",
        "convocatorias": "azul",
        "materiales": "bronce",
        "asistencia": "azul",
        "usuarios": "verde",
    }

    def __init__(self, parent, variante="dashboard", **kwargs):
        super().__init__(
            parent, tono=self.TONOS_SECCION.get(variante, "neutro"), **kwargs
        )
        self._variante = variante
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        constructor = getattr(self, f"_construir_{variante}", None)
        if constructor is None:
            constructor = self._construir_generica
        constructor()
        self.iniciar()

    # ------------------------------------------------------------------
    # Piezas reutilizables
    # ------------------------------------------------------------------
    def _tarjeta(self, parent, **kwargs):
        kwargs.setdefault("fg_color", "white")
        kwargs.setdefault("corner_radius", 18)
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("border_color", self._borde)
        return ctk.CTkFrame(parent, **kwargs)

    def _barra_en(
        self,
        parent,
        x=0,
        y=0,
        width=None,
        height=10,
        relx=None,
        rely=None,
        relwidth=None,
        radio=None,
    ):
        opciones_barra = {"height": height}
        if relwidth is None and width is not None:
            opciones_barra["width"] = width

        barra = self._barra(
            parent,
            **opciones_barra,
            corner_radius=radio if radio is not None else max(3, height // 2),
        )
        opciones = {}
        if relx is not None:
            opciones["relx"] = relx
        else:
            opciones["x"] = x
        if rely is not None:
            opciones["rely"] = rely
        else:
            opciones["y"] = y
        if relwidth is not None:
            opciones["relwidth"] = relwidth
        barra.place(**opciones)
        return barra

    def _fila_lista(self, parent, y, alto=74):
        fila = ctk.CTkFrame(
            parent,
            fg_color=self._fondo,
            corner_radius=14,
            border_width=1,
            border_color=self._borde,
            height=alto,
        )
        fila.place(x=14, y=y, relwidth=0.94)
        self._barra_en(fila, x=14, y=14, width=32, height=32, radio=10)
        self._barra_en(fila, x=56, y=15, relwidth=0.46, height=10)
        self._barra_en(fila, x=56, y=35, relwidth=0.66, height=8)
        self._barra_en(fila, relx=0.82, y=14, width=56, height=18, radio=8)
        return fila

    def _encabezado(self, parent, y=14, titulo_rel=0.4):
        self._barra_en(parent, x=18, y=y, width=62, height=7)
        self._barra_en(parent, x=18, y=y + 15, relwidth=titulo_rel, height=15)

    def _entrada(self, parent, y, alto=30):
        self._barra_en(parent, x=18, y=y, width=64, height=7)
        self._barra_en(
            parent, x=18, y=y + 12, relwidth=0.9, height=alto, radio=8
        )

    # ------------------------------------------------------------------
    # Variantes
    # ------------------------------------------------------------------
    def _construir_dashboard(self):
        self.grid_columnconfigure((0, 1, 2), weight=1, uniform="kpi")
        self.grid_rowconfigure(0, weight=0)
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(2, weight=1)

        for columna in range(3):
            tarjeta = self._tarjeta(self, height=94)
            tarjeta.grid(
                row=0, column=columna, padx=10, pady=10, sticky="nsew"
            )
            tarjeta.grid_propagate(False)
            self._barra_en(tarjeta, x=16, y=25, width=3, height=44, radio=2)
            self._barra_en(tarjeta, x=32, y=21, relwidth=0.44, height=8)
            self._barra_en(
                tarjeta, x=32, y=42, relwidth=0.58, height=18, radio=6
            )
            self._barra_en(
                tarjeta, relx=0.82, y=24, width=38, height=38, radio=12
            )

        agenda = self._tarjeta(self, height=210)
        agenda.grid(
            row=1, column=0, columnspan=3, padx=10, pady=10, sticky="nsew"
        )
        agenda.grid_propagate(False)
        self._encabezado(agenda, y=16, titulo_rel=0.38)
        self._fila_lista(agenda, y=66, alto=64)
        self._fila_lista(agenda, y=138, alto=64)

        avisos = self._tarjeta(self, height=160)
        avisos.grid(
            row=2, column=0, columnspan=3, padx=10, pady=10, sticky="nsew"
        )
        avisos.grid_propagate(False)
        self._encabezado(avisos, y=16, titulo_rel=0.3)
        self._fila_lista(avisos, y=64, alto=72)

    def _construir_convocatorias(self):
        self.grid_columnconfigure(0, weight=5, uniform="col")
        self.grid_columnconfigure(1, weight=6, uniform="col")
        self.grid_rowconfigure(0, weight=1)

        formulario = self._tarjeta(self, height=520)
        formulario.grid(
            row=0, column=0, padx=(0, 6), pady=0, sticky="nsew"
        )
        formulario.grid_propagate(False)
        self._encabezado(formulario, y=16, titulo_rel=0.5)
        for indice in range(5):
            self._entrada(formulario, y=70 + indice * 52)
        self._barra_en(
            formulario, x=18, y=70 + 5 * 52, width=64, height=7
        )
        self._barra_en(
            formulario,
            x=18,
            y=70 + 5 * 52 + 12,
            relwidth=0.9,
            height=64,
            radio=10,
        )
        self._barra_en(
            formulario,
            x=18,
            y=70 + 5 * 52 + 84,
            relwidth=0.5,
            height=36,
            radio=10,
        )

        lista = self._tarjeta(self, height=520)
        lista.grid(row=0, column=1, padx=(6, 0), pady=0, sticky="nsew")
        lista.grid_propagate(False)
        self._encabezado(lista, y=16, titulo_rel=0.4)
        self._barra_en(lista, x=14, y=62, relwidth=0.92, height=28, radio=9)
        self._barra_en(lista, x=14, y=100, relwidth=0.92, height=30, radio=8)
        self._barra_en(lista, x=14, y=140, relwidth=0.44, height=26, radio=8)
        self._barra_en(
            lista, relx=0.52, y=140, relwidth=0.42, height=26, radio=8
        )
        self._fila_lista(lista, y=180, alto=70)
        self._fila_lista(lista, y=258, alto=70)
        self._fila_lista(lista, y=336, alto=70)

    def _construir_materiales(self):
        self.grid_columnconfigure((0, 1), weight=1, uniform="col")
        self.grid_rowconfigure(0, weight=1)

        for columna in range(2):
            tarjeta = self._tarjeta(self, height=520)
            tarjeta.grid(
                row=0,
                column=columna,
                padx=(0, 6) if columna == 0 else (6, 0),
                pady=0,
                sticky="nsew",
            )
            tarjeta.grid_propagate(False)
            self._encabezado(tarjeta, y=16, titulo_rel=0.36)
            self._barra_en(
                tarjeta, x=14, y=62, relwidth=0.92, height=30, radio=8
            )
            self._barra_en(
                tarjeta, x=14, y=102, relwidth=0.44, height=26, radio=8
            )
            self._barra_en(
                tarjeta, relx=0.52, y=102, relwidth=0.42, height=26, radio=8
            )
            for indice in range(3):
                self._fila_lista(
                    tarjeta, y=144 + indice * 78, alto=68
                )

    def _construir_asistencia(self):
        self.grid_rowconfigure(0, weight=3)
        self.grid_rowconfigure(1, weight=2)
        self.grid_columnconfigure(0, weight=1)

        tablero = self._tarjeta(self, height=300)
        tablero.grid(row=0, column=0, pady=(0, 6), sticky="nsew")
        tablero.grid_propagate(False)

        # Columna izquierda: formulario de pase de lista.
        self._encabezado(tablero, y=16, titulo_rel=0.3)
        self._barra_en(
            tablero, x=18, y=62, relwidth=0.42, height=8
        )
        self._barra_en(
            tablero, x=18, y=84, relwidth=0.5, height=30, radio=8
        )
        self._barra_en(
            tablero, x=18, y=130, relwidth=0.28, height=7
        )
        self._barra_en(
            tablero, x=18, y=146, relwidth=0.5, height=28, radio=8
        )
        self._barra_en(
            tablero, x=18, y=190, relwidth=0.5, height=30, radio=8
        )
        self._barra_en(
            tablero, x=18, y=238, relwidth=0.34, height=8
        )

        # Columna derecha: calendario del mes.
        calendario = ctk.CTkFrame(
            tablero,
            fg_color=self._fondo,
            corner_radius=14,
            border_width=1,
            border_color=self._borde,
            height=228,
        )
        calendario.place(relx=0.58, y=54, relwidth=0.38)
        self._barra_en(calendario, relx=0.34, y=12, relwidth=0.32, height=9)
        for columna in range(7):
            self._barra_en(
                calendario,
                x=14 + columna * 32,
                y=34,
                width=20,
                height=6,
                radio=3,
            )
        for fila in range(4):
            for columna in range(7):
                self._barra_en(
                    calendario,
                    x=14 + columna * 32,
                    y=54 + fila * 36,
                    width=24,
                    height=24,
                    radio=7,
                )

        tabla = self._tarjeta(self, height=230)
        tabla.grid(row=1, column=0, pady=(6, 0), sticky="nsew")
        tabla.grid_propagate(False)
        self._barra_en(tabla, x=18, y=16, width=80, height=8)
        for indice in range(4):
            fila = ctk.CTkFrame(
                tabla,
                fg_color=self._fondo,
                corner_radius=12,
                border_width=1,
                border_color=self._borde,
                height=36,
            )
            fila.place(x=14, y=38 + indice * 44, relwidth=0.94)
            self._barra_en(fila, x=12, y=8, width=20, height=20, radio=10)
            self._barra_en(
                fila, x=42, y=13, relwidth=0.26, height=10
            )
            self._barra_en(
                fila, relx=0.55, y=8, relwidth=0.4, height=20, radio=7
            )

    def _construir_usuarios(self):
        self.grid_columnconfigure(0, weight=5, uniform="col")
        self.grid_columnconfigure(1, weight=6, uniform="col")
        self.grid_rowconfigure(0, weight=1)

        formulario = self._tarjeta(self, height=520)
        formulario.grid(
            row=0, column=0, padx=(0, 6), pady=0, sticky="nsew"
        )
        formulario.grid_propagate(False)
        self._encabezado(formulario, y=16, titulo_rel=0.52)
        for indice in range(5):
            self._entrada(formulario, y=74 + indice * 54)
        self._barra_en(
            formulario,
            x=18,
            y=74 + 5 * 54,
            relwidth=0.46,
            height=36,
            radio=10,
        )

        lista = self._tarjeta(self, height=520)
        lista.grid(row=0, column=1, padx=(6, 0), pady=0, sticky="nsew")
        lista.grid_propagate(False)
        self._encabezado(lista, y=16, titulo_rel=0.38)
        self._barra_en(lista, x=14, y=64, relwidth=0.92, height=30, radio=8)
        for indice in range(4):
            fila = ctk.CTkFrame(
                lista,
                fg_color=self._fondo,
                corner_radius=14,
                border_width=1,
                border_color=self._borde,
                height=68,
            )
            fila.place(x=14, y=108 + indice * 78, relwidth=0.94)
            self._barra_en(fila, x=14, y=17, width=34, height=34, radio=17)
            self._barra_en(
                fila, x=58, y=14, relwidth=0.4, height=10
            )
            self._barra_en(
                fila, x=58, y=34, relwidth=0.3, height=8
            )
            self._barra_en(
                fila, relx=0.72, y=20, width=62, height=20, radio=8
            )

    def _construir_generica(self):
        self.grid_columnconfigure((0, 1), weight=1, uniform="col")
        self.grid_rowconfigure(0, weight=1)
        for columna in range(2):
            tarjeta = self._tarjeta(self, height=420)
            tarjeta.grid(
                row=0, column=columna, padx=8, pady=8, sticky="nsew"
            )
            tarjeta.grid_propagate(False)
            self._encabezado(tarjeta, y=18, titulo_rel=0.4)
            for indice in range(3):
                self._fila_lista(
                    tarjeta, y=80 + indice * 90, alto=76
                )
