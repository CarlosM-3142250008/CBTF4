import calendar
import os
import webbrowser
from datetime import date, datetime
from tkinter import messagebox
import customtkinter as ctk

from views.dropdown import Dropdown
from views.icons import VERDE, icono, logo_drive
from views.skeleton import SkeletonTabla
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
    COLOR_PRIMARIO,
    COLOR_PRIMARIO_HOVER,
    COLOR_SECUNDARIO,
    COLOR_SECUNDARIO_HOVER,
    COLOR_TEXTO,
    COLOR_TEXTO_SUAVE,
    COLOR_TITULO,
    crear_tarjeta_tinte,
)


MESES_ES = [
    "", "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]
DIAS_SEMANA_ES = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
SIN_CONVOCATORIAS_LABEL = "Sin convocatorias vigentes"

MOTIVOS_RETARDO = [
    "Sin motivo",
    "Personal",
    "Académico",
    "Médico / ISSSTE",
    "Comisión del plantel",
    "Tránsito / Clima",
]

MOTIVOS_JUSTIFICADO = [
    "Personal",
    "Académico",
    "Médico / ISSSTE",
    "Comisión del plantel",
    "Trámite oficial",
    "Otro motivo",
]

COLOR_ACADEMIA_BG = "#E7DEC3"
COLOR_ACADEMIA_HOVER = "#DDD0A8"
COLOR_ACADEMIA_BORDE = "#B89B5E"
COLOR_ACADEMIA_TEXTO = "#5C4719"

ESTILOS_ESTATUS = {
    "Presente": ("#DCE6D5", "#2F4F28", "#9FB590"),
    "Ausente": ("#F0DCD6", "#6B2D22", "#CFA397"),
    "Retardo": ("#F2E4C4", "#694912", "#CFA85E"),
    "Justificado": ("#E5E1CC", "#494724", "#B5B084"),
}


class AsistenciaView(ctk.CTkFrame):
    def __init__(self, parent_container):
        super().__init__(parent_container, fg_color="transparent")

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.COLOR_LABEL = COLOR_TEXTO
        self.COLOR_ENTRY_BG = COLOR_INPUT_BG

        hoy = date.today()
        hoy_str = hoy.strftime("%Y-%m-%d")
        self.fecha_seleccionada = hoy
        self.mes_visible = hoy.month
        self.anio_visible = hoy.year
        self.fechas_reunion = {hoy_str}
        self.fechas_academia = set()
        self._firma_calendario = None

        self._mapa_sesiones = {}
        self._fechas_sesiones = {}
        self._solo_lectura = False
        self._asistencia_guardada = False
        self._ultimo_reporte_enlace = None
        self._reporte_ya_subido = False

        self.on_seleccionar_fecha = None
        self.on_cambiar_sesion = None
        self.on_cambiar_momento = None
        self.on_cambiar_filtro = None

        self.dict_widgets_estado = {}
        self._botones_calendario = []
        # Estado ya aplicado a cada celda: permite saltar los repintados que
        # no cambian nada al mover el calendario entre meses.
        self._estado_calendario = []
        self._datos_cargados = False

        self.scroll_principal = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.scroll_principal.grid(row=0, column=0, sticky="nsew", padx=12, pady=(8, 4))
        self.scroll_principal.grid_columnconfigure(0, weight=1)

        self.frame_tablero = ctk.CTkFrame(
            self.scroll_principal, fg_color="white", corner_radius=18
        )
        self.frame_tablero.grid(row=0, column=0, padx=4, pady=(2, 10), sticky="ew")
        self.frame_tablero.grid_columnconfigure(0, weight=3, minsize=310)
        self.frame_tablero.grid_columnconfigure(1, weight=2, minsize=285)

        self._construir_panel_filtros()
        self._construir_tablero_calendario()

        self.frame_lista_profesores = ctk.CTkFrame(
            self.scroll_principal, fg_color="white", corner_radius=18
        )
        self.frame_lista_profesores.grid(row=1, column=0, sticky="ew", padx=4, pady=(0, 10))
        self.frame_lista_profesores.grid_columnconfigure(0, weight=1)

        barra_inferior = ctk.CTkFrame(self, fg_color="transparent")
        barra_inferior.grid(row=1, column=0, padx=16, pady=(2, 10), sticky="ew")
        barra_inferior.grid_columnconfigure(0, weight=1)
        barra_inferior.grid_columnconfigure(1, weight=0)
        barra_inferior.grid_columnconfigure(2, weight=0)

        self.btn_guardar_asistencia = ctk.CTkButton(
            barra_inferior,
            text="  Guardar asistencia de la sesión",
            image=icono("save", 17, TEXTO_INVERSO),
            compound="left",
            fg_color=COLOR_PRIMARIO,
            hover_color=COLOR_PRIMARIO_HOVER,
            font=fuente_titulo(12),
            height=42,
            corner_radius=12,
        )
        self.btn_guardar_asistencia.grid(row=0, column=0, padx=(0, 8), sticky="ew")

        self.btn_generar_reporte = ctk.CTkButton(
            barra_inferior,
            text="  Subir reporte a Drive",
            image=icono("upload", 16, TEXTO_INVERSO),
            compound="left",
            fg_color=COLOR_SECUNDARIO,
            hover_color=COLOR_SECUNDARIO_HOVER,
            text_color=TEXTO_INVERSO,
            text_color_disabled=TEXTO_INVERSO,
            font=fuente_titulo(12),
            height=42,
            width=205,
            corner_radius=12,
        )
        self.btn_generar_reporte.grid(row=0, column=1, padx=(0, 8), sticky="e")

        self.btn_abrir_reporte = ctk.CTkButton(
            barra_inferior,
            text="  Abrir en Drive",
            image=logo_drive(17) or icono("external-link", 15, COLOR_PRIMARIO),
            compound="left",
            fg_color=COLOR_EDITAR_FONDO,
            hover_color="#DCE2CF",
            text_color=COLOR_PRIMARIO,
            text_color_disabled=COLOR_PRIMARIO,
            border_width=1,
            border_color="#C9D1BC",
            font=fuente_titulo(11),
            height=42,
            width=150,
            corner_radius=12,
            command=self._abrir_ultimo_reporte,
        )
        self.btn_abrir_reporte.grid(row=0, column=2, sticky="e")

        self._renderizar_calendario()

    def establecer_estado_reporte(self, nombre_archivo, enlace, ya_subido=False):
        self._ultimo_reporte_enlace = enlace
        self._reporte_ya_subido = bool(ya_subido)

        if self._reporte_ya_subido:
            self.btn_generar_reporte.configure(
                state="disabled",
                text="  Reporte ya subido",
                fg_color="#8C9A86",
            )
            self.btn_abrir_reporte.configure(
                fg_color=COLOR_EDITAR_FONDO,
                border_color=COLOR_PRIMARIO,
                text="  Abrir en Drive",
            )
            self.lbl_fecha_activa.configure(
                text=f"  Fecha activa: {self.fecha_seleccionada.strftime('%Y-%m-%d')} · Subido a Drive"
            )
        else:
            self.btn_generar_reporte.configure(
                state="normal",
                text="  Subir reporte a Drive",
                fg_color=COLOR_SECUNDARIO,
            )
            self.btn_abrir_reporte.configure(
                fg_color=COLOR_EDITAR_FONDO,
                border_color="#C9D1BC",
                text="  Abrir en Drive",
            )
            self.lbl_fecha_activa.configure(
                text=f"  Fecha activa: {self.fecha_seleccionada.strftime('%Y-%m-%d')}"
            )

    def establecer_ultimo_reporte(self, nombre_archivo, enlace):
        self.establecer_estado_reporte(
            nombre_archivo=nombre_archivo,
            enlace=enlace,
            ya_subido=bool(enlace),
        )

    def _abrir_ultimo_reporte(self):
        if not self._ultimo_reporte_enlace:
            messagebox.showinfo(
                "Sin reporte generado",
                "Primero genera y sube el reporte a Drive para poder abrirlo.",
            )
            return

        enlace = str(self._ultimo_reporte_enlace).strip()
        try:
            if os.name == "nt":
                os.startfile(enlace)
            else:
                webbrowser.open(enlace)
        except Exception as e:
            try:
                webbrowser.open(enlace)
            except Exception:
                messagebox.showerror(
                    "Error al abrir enlace",
                    f"No se pudo abrir el enlace en el navegador:\n{enlace}\n\nDetalle: {e}",
                )

    def _construir_panel_filtros(self):
        col_izq = ctk.CTkFrame(self.frame_tablero, fg_color="transparent")
        col_izq.grid(row=0, column=0, padx=(18, 10), pady=14, sticky="nsew")
        col_izq.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            col_izq,
            text="PASE DE LISTA",
            font=fuente_etiqueta(8),
            text_color=COLOR_PRIMARIO,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            col_izq,
            text="  Control de Asistencia",
            image=icono("clipboard-check", 19, VERDE),
            compound="left",
            font=fuente_titulo(17),
            text_color=COLOR_TITULO,
        ).grid(row=1, column=0, pady=(1, 4), sticky="w")

        ctk.CTkLabel(
            col_izq,
            text="Selecciona una convocatoria vigente o consulta días anteriores en el calendario.",
            font=fuente(10),
            text_color=COLOR_TEXTO_SUAVE,
            wraplength=340,
            justify="left",
        ).grid(row=2, column=0, pady=(0, 10), sticky="w")

        ctk.CTkLabel(
            col_izq,
            text="CONVOCATORIA / SESIÓN",
            font=fuente_etiqueta(9),
            text_color=self.COLOR_LABEL,
        ).grid(row=3, column=0, pady=(0, 3), sticky="w")

        self.combo_sesion = Dropdown(
            col_izq,
            values=[SIN_CONVOCATORIAS_LABEL],
            height=34,
            font=fuente(11),
            dropdown_font=fuente(11),
            command=self._disparar_cambio_sesion,
        )
        self.combo_sesion.set(SIN_CONVOCATORIAS_LABEL)
        self.combo_sesion.grid(row=4, column=0, pady=(0, 10), sticky="ew")

        ctk.CTkLabel(
            col_izq,
            text="MOMENTO DEL REGISTRO",
            font=fuente_etiqueta(9),
            text_color=self.COLOR_LABEL,
        ).grid(row=5, column=0, pady=(0, 3), sticky="w")

        self.combo_momento = Dropdown(
            col_izq,
            values=["Inicio de Sesión", "Mitad de Sesión", "Final de Sesión"],
            height=34,
            font=fuente(11),
            dropdown_font=fuente(11),
            command=self._disparar_cambio_momento,
        )
        self.combo_momento.grid(row=6, column=0, pady=(0, 12), sticky="ew")

        tarjeta_fecha = ctk.CTkFrame(
            col_izq,
            fg_color=COLOR_EDITAR_FONDO,
            border_width=1,
            border_color="#C9D1BC",
            corner_radius=12,
        )
        tarjeta_fecha.grid(row=7, column=0, sticky="ew")
        tarjeta_fecha.grid_columnconfigure(0, weight=1)

        self.lbl_fecha_activa = ctk.CTkLabel(
            tarjeta_fecha,
            text=f"  Fecha activa: {self.fecha_seleccionada.strftime('%Y-%m-%d')}",
            image=icono("calendar", 14, COLOR_PRIMARIO),
            compound="left",
            font=fuente_titulo(11),
            text_color=COLOR_PRIMARIO,
        )
        self.lbl_fecha_activa.grid(row=0, column=0, padx=12, pady=8, sticky="w")

    def _configuracion_celda(self, dia_num, fecha_celda, hoy, hoy_str, sel_str):
        """Opciones visuales exactas de una celda del calendario."""
        if dia_num == 0:
            return (
                {
                    "text": "",
                    "state": "disabled",
                    "fg_color": "#F7F8F2",
                    "hover_color": "#F7F8F2",
                    "text_color": "#C7CBB8",
                    "text_color_disabled": "#C7CBB8",
                    "border_width": 0,
                    "command": None,
                },
                "vacio",
            )

        fecha_str = fecha_celda.strftime("%Y-%m-%d")
        es_academia = fecha_str in self.fechas_academia
        habilitado = (
            (fecha_str in self.fechas_reunion)
            or es_academia
            or (fecha_str == hoy_str)
            or (fecha_celda < hoy)
        )
        comando = lambda f=fecha_celda: self._seleccionar_dia(f)

        if fecha_str == sel_str:
            clase = "seleccionado_academia" if es_academia else "seleccionado"
            opciones = {
                "text": str(dia_num),
                "state": "normal",
                "fg_color": COLOR_PRIMARIO,
                "hover_color": COLOR_PRIMARIO_HOVER,
                "text_color": TEXTO_INVERSO,
                "border_width": 2 if es_academia else 0,
                "border_color": (
                    COLOR_ACADEMIA_BORDE if es_academia else COLOR_PRIMARIO
                ),
                "command": comando,
            }
        elif es_academia:
            clase = "academia"
            opciones = {
                "text": str(dia_num),
                "state": "normal",
                "fg_color": COLOR_ACADEMIA_BG,
                "hover_color": COLOR_ACADEMIA_HOVER,
                "text_color": COLOR_ACADEMIA_TEXTO,
                "border_width": 1,
                "border_color": COLOR_ACADEMIA_BORDE,
                "command": comando,
            }
        elif habilitado:
            clase = "habilitado"
            opciones = {
                "text": str(dia_num),
                "state": "normal",
                "fg_color": COLOR_EDITAR_FONDO,
                "hover_color": "#DCE2CF",
                "text_color": COLOR_PRIMARIO,
                "border_width": 1,
                "border_color": "#C9D1BC",
                "command": comando,
            }
        else:
            clase = "deshabilitado"
            opciones = {
                "text": str(dia_num),
                "state": "disabled",
                "fg_color": "#EEF0E7",
                "hover_color": "#EEF0E7",
                "text_color": "#A9B29F",
                "text_color_disabled": "#A9B29F",
                "border_width": 0,
                "command": None,
            }

        return opciones, clase

    def _construir_tablero_calendario(self):
        col_der = ctk.CTkFrame(
            self.frame_tablero,
            fg_color="#F7F8F2",
            border_width=1,
            border_color="#E3E7D9",
            corner_radius=14,
        )
        col_der.grid(row=0, column=1, padx=(6, 16), pady=14, sticky="ne")

        nav = ctk.CTkFrame(col_der, fg_color="transparent")
        nav.grid(row=0, column=0, padx=10, pady=(10, 4), sticky="ew")
        nav.grid_columnconfigure(1, weight=1)

        self.btn_mes_anterior = ctk.CTkButton(
            nav,
            text="‹",
            width=26,
            height=24,
            fg_color="#E1E5D7",
            hover_color="#D8DDCC",
            text_color=COLOR_TITULO,
            font=fuente_titulo(13),
            command=self._ir_mes_anterior,
        )
        self.btn_mes_anterior.grid(row=0, column=0, sticky="w")

        self.lbl_mes_anio = ctk.CTkLabel(
            nav,
            text="",
            font=fuente_titulo(11),
            text_color=COLOR_TITULO,
        )
        self.lbl_mes_anio.grid(row=0, column=1, padx=6)

        acciones_nav = ctk.CTkFrame(nav, fg_color="transparent")
        acciones_nav.grid(row=0, column=2, sticky="e")

        self.btn_ir_hoy = ctk.CTkButton(
            acciones_nav,
            text="Hoy",
            width=40,
            height=24,
            fg_color=COLOR_EDITAR_FONDO,
            hover_color="#DCE2CF",
            text_color=COLOR_PRIMARIO,
            font=fuente_etiqueta(9),
            command=self._ir_a_hoy,
        )
        self.btn_ir_hoy.pack(side="left", padx=(0, 4))

        self.btn_mes_siguiente = ctk.CTkButton(
            acciones_nav,
            text="›",
            width=26,
            height=24,
            fg_color="#E1E5D7",
            hover_color="#D8DDCC",
            text_color=COLOR_TITULO,
            font=fuente_titulo(13),
            command=self._ir_mes_siguiente,
        )
        self.btn_mes_siguiente.pack(side="left")

        self.grid_dias = ctk.CTkFrame(col_der, fg_color="transparent")
        self.grid_dias.grid(row=1, column=0, padx=8, pady=(2, 4))

        for idx, nombre_dia in enumerate(DIAS_SEMANA_ES):
            ctk.CTkLabel(
                self.grid_dias,
                text=nombre_dia,
                width=34,
                font=fuente_etiqueta(8),
                text_color=COLOR_TEXTO_SUAVE,
            ).grid(row=0, column=idx, padx=2, pady=(0, 2))

        hoy = date.today()
        hoy_str = hoy.strftime("%Y-%m-%d")
        sel_str = self.fecha_seleccionada.strftime("%Y-%m-%d")
        semanas = calendar.monthcalendar(self.anio_visible, self.mes_visible)
        while len(semanas) < 6:
            semanas.append([0] * 7)

        for fila in range(6):
            fila_botones = []
            estado_fila = []
            for col in range(7):
                dia_num = semanas[fila][col]
                fecha_celda = (
                    date(self.anio_visible, self.mes_visible, dia_num)
                    if dia_num
                    else None
                )
                opciones, clase = self._configuracion_celda(
                    dia_num, fecha_celda, hoy, hoy_str, sel_str
                )
                btn = ctk.CTkButton(
                    self.grid_dias,
                    width=34,
                    height=25,
                    corner_radius=7,
                    font=fuente_dato(10),
                    **opciones,
                )
                btn.grid(row=fila + 1, column=col, padx=2, pady=2)
                fila_botones.append(btn)
                estado_fila.append(
                    (clase, str(dia_num) if dia_num else "", fecha_celda)
                )
            self._botones_calendario.append(fila_botones)
            self._estado_calendario.append(estado_fila)

        self.lbl_mes_anio.configure(
            text=f"{MESES_ES[self.mes_visible]} {self.anio_visible}"
        )
        # La primera pasada ya quedó aplicada al crear los botones; esta firma
        # evita que el controlador los repinte otra vez al entrar al módulo.
        self._firma_calendario = (
            self.anio_visible,
            self.mes_visible,
            sel_str,
            hoy_str,
            frozenset(self.fechas_reunion),
            frozenset(self.fechas_academia),
        )

        leyenda = ctk.CTkFrame(col_der, fg_color="transparent")
        leyenda.grid(row=2, column=0, padx=10, pady=(4, 8), sticky="w")

        ctk.CTkLabel(
            leyenda,
            text="● Academia",
            font=fuente_etiqueta(8),
            text_color=COLOR_ACADEMIA_TEXTO,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            leyenda,
            text="● Consulta / Hoy",
            font=fuente(8),
            text_color=COLOR_PRIMARIO,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkLabel(
            leyenda,
            text="● Sin actividad",
            font=fuente(8),
            text_color=COLOR_TEXTO_SUAVE,
        ).pack(side="left")

    def actualizar_sesiones_convocatorias(self, convocatorias):
        seleccion_previa = self.combo_sesion.get()
        id_previo = self._mapa_sesiones.get(seleccion_previa)

        self._mapa_sesiones.clear()
        self._fechas_sesiones.clear()
        etiquetas = []

        for conv in convocatorias or []:
            id_conv = conv.get("id_convocatoria")
            tipo = conv.get("tipo_sesion") or "Sesión"
            academia = conv.get("nombre_academia") or "General"
            fh = conv.get("fecha_hora_inicio")

            fecha_str = ""
            hora_str = ""
            if hasattr(fh, "strftime"):
                fecha_str = fh.strftime("%Y-%m-%d")
                hora_str = fh.strftime("%H:%M")
            elif fh:
                texto = str(fh)
                fecha_str = texto[:10]
                hora_str = texto[11:16]

            etiqueta = f"{academia} · {tipo}"
            if fecha_str:
                etiqueta += f" ({fecha_str}" + (f" {hora_str}" if hora_str else "") + ")"

            if etiqueta in self._mapa_sesiones:
                etiqueta = f"{etiqueta} [#{id_conv}]"

            self._mapa_sesiones[etiqueta] = id_conv
            if fecha_str:
                self._fechas_sesiones[etiqueta] = fecha_str
            etiquetas.append(etiqueta)

        if not etiquetas:
            self.combo_sesion.configure(values=[SIN_CONVOCATORIAS_LABEL])
            self.combo_sesion.set(SIN_CONVOCATORIAS_LABEL)
            return

        self.combo_sesion.configure(values=etiquetas)

        elegida = None
        if id_previo is not None:
            for etq, cid in self._mapa_sesiones.items():
                if cid == id_previo:
                    elegida = etq
                    break

        self.combo_sesion.set(elegida or etiquetas[0])

    def establecer_fecha_sin_disparar(self, fecha_str):
        try:
            nueva = datetime.strptime(fecha_str[:10], "%Y-%m-%d").date()
        except Exception:
            return
        self.fecha_seleccionada = nueva
        self.mes_visible = nueva.month
        self.anio_visible = nueva.year
        self.lbl_fecha_activa.configure(
            text=f"  Fecha activa: {nueva.strftime('%Y-%m-%d')}"
        )
        self._renderizar_calendario()

    def _renderizar_calendario(self, forzar=False):
        hoy = date.today()
        hoy_str = hoy.strftime("%Y-%m-%d")
        sel_str = self.fecha_seleccionada.strftime("%Y-%m-%d")

        firma = (
            self.anio_visible,
            self.mes_visible,
            sel_str,
            hoy_str,
            frozenset(self.fechas_reunion),
            frozenset(self.fechas_academia),
        )
        if not forzar and firma == self._firma_calendario:
            return
        self._firma_calendario = firma

        self.lbl_mes_anio.configure(
            text=f"{MESES_ES[self.mes_visible]} {self.anio_visible}"
        )

        semanas = calendar.monthcalendar(self.anio_visible, self.mes_visible)
        while len(semanas) < 6:
            semanas.append([0] * 7)

        for r in range(6):
            for c in range(7):
                dia_num = semanas[r][c]
                btn = self._botones_calendario[r][c]
                fecha_celda = (
                    date(self.anio_visible, self.mes_visible, dia_num)
                    if dia_num
                    else None
                )
                opciones, clase = self._configuracion_celda(
                    dia_num, fecha_celda, hoy, hoy_str, sel_str
                )
                nuevo_estado = (
                    clase,
                    str(dia_num) if dia_num else "",
                    fecha_celda,
                )
                anterior = self._estado_calendario[r][c]

                if nuevo_estado == anterior:
                    continue

                if anterior is None or anterior[0] != clase:
                    btn.configure(**opciones)
                else:
                    # Misma apariencia: solo cambian el día visible o la
                    # fecha que selecciona el botón. No hace falta repintar
                    # el fondo ni los bordes.
                    cambios = {}
                    if anterior[1] != nuevo_estado[1]:
                        cambios["text"] = nuevo_estado[1]
                    if anterior[2] != fecha_celda:
                        cambios["command"] = opciones.get("command")
                    if cambios:
                        btn.configure(**cambios)

                self._estado_calendario[r][c] = nuevo_estado

    def _seleccionar_dia(self, nueva_fecha):
        self.fecha_seleccionada = nueva_fecha
        self.mes_visible = nueva_fecha.month
        self.anio_visible = nueva_fecha.year
        self.lbl_fecha_activa.configure(
            text=f"  Fecha activa: {nueva_fecha.strftime('%Y-%m-%d')}"
        )
        self._renderizar_calendario()
        if callable(self.on_seleccionar_fecha):
            self.on_seleccionar_fecha(nueva_fecha.strftime("%Y-%m-%d"))

    def _ir_mes_anterior(self):
        if self.mes_visible == 1:
            self.mes_visible = 12
            self.anio_visible -= 1
        else:
            self.mes_visible -= 1
        self._renderizar_calendario()

    def _ir_mes_siguiente(self):
        if self.mes_visible == 12:
            self.mes_visible = 1
            self.anio_visible += 1
        else:
            self.mes_visible += 1
        self._renderizar_calendario()

    def _ir_a_hoy(self):
        self._seleccionar_dia(date.today())

    def actualizar_fechas_habilitadas(self, fechas_reunion, fechas_academia=None):
        hoy_str = date.today().strftime("%Y-%m-%d")
        self.fechas_reunion = set(fechas_reunion or []) | {hoy_str}
        self.fechas_academia = set(fechas_academia or [])
        self._renderizar_calendario()

    def _disparar_cambio_sesion(self, *_args):
        if callable(self.on_cambiar_sesion):
            self.on_cambiar_sesion()
        elif callable(self.on_cambiar_filtro):
            self.on_cambiar_filtro()

    def _disparar_cambio_momento(self, *_args):
        if callable(self.on_cambiar_momento):
            self.on_cambiar_momento()
        elif callable(self.on_cambiar_filtro):
            self.on_cambiar_filtro()

    def obtener_filtros_actuales(self):
        sesion_texto = self.combo_sesion.get()
        momento_texto = self.combo_momento.get()
        id_sesion = self._mapa_sesiones.get(sesion_texto)
        fecha_sesion = self._fechas_sesiones.get(sesion_texto)
        return {
            "id_sesion": id_sesion,
            "sesion_texto": sesion_texto,
            "fecha_sesion": fecha_sesion,
            "fecha": self.fecha_seleccionada.strftime("%Y-%m-%d"),
            "momento": momento_texto,
        }

    def mostrar_cargando(self):
        if self._datos_cargados:
            return
        for widget in self.frame_lista_profesores.winfo_children():
            widget.destroy()
        SkeletonTabla(self.frame_lista_profesores, filas=5, tono="azul")

    def _configurar_panel_detalle(self, widgets, estatus, reset_valores=True):
        frame_detalle = widgets["frame_detalle"]
        lbl_minutos = widgets["lbl_minutos"]
        entry_minutos = widgets["minutos"]
        combo_motivo = widgets["motivo"]

        if estatus == "Retardo":
            opciones = MOTIVOS_RETARDO
            frame_detalle.grid(row=1, column=0, columnspan=2, padx=16, pady=(0, 10), sticky="ew")
            lbl_minutos.pack(side="left", padx=(12, 6), pady=7)
            entry_minutos.pack(side="left", padx=(0, 14), pady=7)
            combo_motivo.configure(values=opciones)
            if reset_valores and not self._solo_lectura:
                entry_minutos.delete(0, "end")
                entry_minutos.insert(0, "0")
                combo_motivo.set("Sin motivo")
        elif estatus == "Justificado":
            opciones = MOTIVOS_JUSTIFICADO
            frame_detalle.grid(row=1, column=0, columnspan=2, padx=16, pady=(0, 10), sticky="ew")
            lbl_minutos.pack_forget()
            entry_minutos.pack_forget()
            combo_motivo.configure(values=opciones)
            if reset_valores and not self._solo_lectura:
                entry_minutos.delete(0, "end")
                entry_minutos.insert(0, "0")
                combo_motivo.set("Personal")
        else:
            frame_detalle.grid_remove()
            if reset_valores and not self._solo_lectura:
                entry_minutos.delete(0, "end")
                entry_minutos.insert(0, "0")
                combo_motivo.configure(values=MOTIVOS_RETARDO)
                try:
                    combo_motivo.set("Sin motivo")
                except Exception:
                    pass

    def _construir_badge_consulta(self, contenedor, estatus, minutos, motivo, tiene_registro):
        bg, fg, borde = ESTILOS_ESTATUS.get(
            estatus, ("#EEF0E7", COLOR_TEXTO, "#C9D1BC")
        )
        if not tiene_registro:
            texto = f"Sin registro ({estatus})"
        elif estatus == "Retardo":
            detalle_min = f"{minutos} min" if minutos > 0 else "Retardo"
            detalle_mot = f" · {motivo}" if motivo and motivo != "Sin motivo" else ""
            texto = f"Retardo · {detalle_min}{detalle_mot}"
        elif estatus == "Justificado":
            detalle_mot = f" · {motivo}" if motivo and motivo != "Sin motivo" else ""
            texto = f"Justificado{detalle_mot}"
        else:
            texto = estatus

        badge = ctk.CTkFrame(
            contenedor,
            fg_color=bg,
            border_width=1,
            border_color=borde,
            corner_radius=9,
        )
        badge.pack(side="left")

        ctk.CTkLabel(
            badge,
            text=f"  {texto}  ",
            font=fuente_etiqueta(10),
            text_color=fg,
        ).pack(padx=6, pady=5)

    def cargar_datos(
        self,
        lista_profesores=None,
        fecha=None,
        momento=None,
        mensaje_vacio="No hay docentes registrados para mostrar en esta sesión.",
        solo_lectura=False,
        asistencia_guardada=False,
    ):
        self._datos_cargados = True
        self._solo_lectura = bool(solo_lectura)
        self._asistencia_guardada = bool(asistencia_guardada)

        for widget in self.frame_lista_profesores.winfo_children():
            widget.destroy()

        self.dict_widgets_estado.clear()

        if self._solo_lectura:
            texto_guardar = (
                "  Asistencia ya guardada"
                if self._asistencia_guardada
                else "  Guardar asistencia de la sesión"
            )
            self.btn_guardar_asistencia.configure(
                state="disabled", text=texto_guardar
            )
        else:
            self.btn_guardar_asistencia.configure(
                state="normal", text="  Guardar asistencia de la sesión"
            )

        if not lista_profesores:
            ctk.CTkLabel(
                self.frame_lista_profesores,
                text=mensaje_vacio,
                font=fuente(12),
                text_color=COLOR_TEXTO_SUAVE,
            ).pack(pady=32)
            return

        fecha_mostrada = fecha or self.fecha_seleccionada.strftime("%Y-%m-%d")
        momento_mostrado = momento or self.combo_momento.get()
        con_historial = sum(1 for p in lista_profesores if p.get("tiene_registro"))

        texto_resumen = f"DOCENTES · {fecha_mostrada} · {momento_mostrado}"
        if self._asistencia_guardada:
            texto_resumen += " · Asistencia ya guardada"
        elif self._solo_lectura:
            texto_resumen += " · Solo consulta"
        elif con_historial > 0:
            texto_resumen += f" ({con_historial} guardados)"
        else:
            texto_resumen += " (Sin registro previo)"

        header = ctk.CTkFrame(
            self.frame_lista_profesores, fg_color="#EEF0E7", corner_radius=10
        )
        header.pack(fill="x", padx=14, pady=(14, 6))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text=texto_resumen,
            font=fuente_etiqueta(9),
            text_color=COLOR_TEXTO,
        ).grid(row=0, column=0, padx=16, pady=8, sticky="w")
        ctk.CTkLabel(
            header,
            text="ESTATUS DE ASISTENCIA",
            font=fuente_etiqueta(9),
            text_color=COLOR_TEXTO,
        ).grid(row=0, column=1, padx=16, pady=8, sticky="e")

        for idx, prof in enumerate(lista_profesores):
            prof_id = prof["id"]
            estatus_inicial = prof.get("estatus") or "Presente"
            minutos_inicial = int(prof.get("minutos_retardo") or 0)
            motivo_inicial = prof.get("motivo_justificacion") or "Sin motivo"
            tiene_registro = bool(prof.get("tiene_registro"))

            es_ultimo = idx == len(lista_profesores) - 1
            item = crear_tarjeta_tinte(self.frame_lista_profesores, "azul")
            item.pack(fill="x", padx=14, pady=(4, 14 if es_ultimo else 4))
            item.grid_columnconfigure(0, weight=1)

            cont_izq = ctk.CTkFrame(item, fg_color="transparent")
            cont_izq.grid(row=0, column=0, padx=16, pady=10, sticky="w")

            ctk.CTkLabel(
                cont_izq,
                text=f"  {prof['nombre']}",
                image=icono("user-round", 15, COLOR_SECUNDARIO),
                compound="left",
                font=fuente_titulo(12),
                text_color=COLOR_TITULO,
            ).pack(side="left")

            if tiene_registro and not self._solo_lectura:
                ctk.CTkLabel(
                    cont_izq,
                    text=" Guardado ",
                    font=fuente_etiqueta(8),
                    text_color=COLOR_PRIMARIO,
                    fg_color=COLOR_EDITAR_FONDO,
                    corner_radius=6,
                ).pack(side="left", padx=(8, 0))

            cont_derecho = ctk.CTkFrame(item, fg_color="transparent")
            cont_derecho.grid(row=0, column=1, padx=16, pady=8, sticky="e")

            if self._solo_lectura:
                self._construir_badge_consulta(
                    cont_derecho,
                    estatus=estatus_inicial,
                    minutos=minutos_inicial,
                    motivo=motivo_inicial,
                    tiene_registro=tiene_registro,
                )
                continue

            seg_button = ctk.CTkSegmentedButton(
                cont_derecho,
                values=["Presente", "Ausente", "Retardo", "Justificado"],
                fg_color="#E1E5D7",
                selected_color="#C7CBB8",
                selected_hover_color="#BAC0A9",
                unselected_color="#E1E5D7",
                unselected_hover_color="#D8DDCC",
                text_color=COLOR_TITULO,
                border_width=0,
                corner_radius=10,
                height=32,
                font=fuente(10),
                command=lambda val, pid=prof_id: self._configurar_panel_detalle(
                    self.dict_widgets_estado[pid], val, reset_valores=True
                ),
            )
            seg_button.set(estatus_inicial)
            seg_button.pack(side="left")

            frame_detalle = ctk.CTkFrame(
                item,
                fg_color="#F7F8F2",
                corner_radius=10,
                border_width=1,
                border_color="#E3E7D9",
            )

            lbl_minutos = ctk.CTkLabel(
                frame_detalle,
                text="MINUTOS:",
                font=fuente_etiqueta(8),
                text_color=COLOR_TEXTO_SUAVE,
            )
            lbl_minutos.pack(side="left", padx=(12, 6), pady=7)

            entry_minutos = ctk.CTkEntry(
                frame_detalle,
                width=64,
                height=30,
                placeholder_text="0",
                fg_color="#FFFFFF",
                text_color=COLOR_TEXTO,
                font=fuente_dato(10),
            )
            entry_minutos.insert(
                0, str(minutos_inicial if estatus_inicial == "Retardo" else 0)
            )
            entry_minutos.pack(side="left", padx=(0, 14), pady=7)

            ctk.CTkLabel(
                frame_detalle,
                text="MOTIVO:",
                font=fuente_etiqueta(8),
                text_color=COLOR_TEXTO_SUAVE,
            ).pack(side="left", padx=(12 if estatus_inicial == "Justificado" else 0, 6), pady=7)

            opciones_iniciales = (
                MOTIVOS_JUSTIFICADO
                if estatus_inicial == "Justificado"
                else MOTIVOS_RETARDO
            )

            combo_motivo = Dropdown(
                frame_detalle,
                width=210,
                height=30,
                values=opciones_iniciales,
                font=fuente(10),
                dropdown_font=fuente(10),
            )
            if estatus_inicial in ("Retardo", "Justificado") and motivo_inicial in opciones_iniciales:
                combo_motivo.set(motivo_inicial)
            else:
                combo_motivo.set(
                    "Personal" if estatus_inicial == "Justificado" else "Sin motivo"
                )
            combo_motivo.pack(side="left", padx=(0, 12), pady=7)

            widgets_item = {
                "estatus": seg_button,
                "frame_detalle": frame_detalle,
                "lbl_minutos": lbl_minutos,
                "minutos": entry_minutos,
                "motivo": combo_motivo,
            }
            self.dict_widgets_estado[prof_id] = widgets_item

            self._configurar_panel_detalle(
                widgets_item, estatus_inicial, reset_valores=False
            )

    def obtener_datos_para_guardar(self):
        if self._solo_lectura:
            return None

        filtros = self.obtener_filtros_actuales()
        if not filtros:
            return None

        registros = {}
        for prof_id, dict_w in self.dict_widgets_estado.items():
            estado = dict_w["estatus"].get()
            min_val = 0
            motivo_val = "Sin motivo"

            if estado == "Retardo":
                texto_min = dict_w["minutos"].get().strip()
                try:
                    min_val = max(0, int(texto_min))
                except ValueError:
                    min_val = 0
                motivo_val = dict_w["motivo"].get() or "Sin motivo"
            elif estado == "Justificado":
                motivo_val = dict_w["motivo"].get() or "Personal"

            registros[prof_id] = {
                "estado": estado,
                "minutos": min_val,
                "motivo": motivo_val,
            }

        return {
            "id_sesion": filtros["id_sesion"],
            "fecha": filtros["fecha"],
            "momento": filtros["momento"],
            "registros": registros,
        }