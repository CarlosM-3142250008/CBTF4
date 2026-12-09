import os
import sys
import tempfile
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from models.drive_service import DriveService
from models.rutas_app import carpeta_recursos

ORDEN_MOMENTOS = (
    "Inicio de Sesión",
    "Mitad de Sesión",
    "Final de Sesión",
)


def _ruta_recurso(ruta_relativa):
    return os.path.join(str(carpeta_recursos()), ruta_relativa)


class ReporteService:
    def __init__(self):
        self.drive = None

    def _obtener_drive(self):
        if self.drive is None:
            try:
                self.drive = DriveService()
            except Exception as error:
                print(f"--> No se pudo inicializar Google Drive: {error}")
                return None
        return self.drive

    def generar_y_subir_asistencias(
        self,
        filas,
        etiqueta="General",
        subcarpeta="Reportes",
        nombre_archivo=None,
    ):
        if not filas:
            return None

        if nombre_archivo:
            nombre_reporte = os.path.basename(str(nombre_archivo))
        else:
            marca = datetime.now().strftime("%Y%m%d_%H%M%S")
            nombre_limpio = "".join(
                c for c in str(etiqueta) if c.isalnum() or c in ("-", "_")
            ).strip() or "General"
            nombre_reporte = f"Reporte_Asistencia_{nombre_limpio}_{marca}.pdf"

        # El archivo temporal usa un nombre aleatorio para que dos intentos
        # simultáneos no escriban sobre el mismo PDF. El nombre definitivo
        # se envía por separado a Drive y es estable por sesión y fecha.
        descriptor, ruta_temp = tempfile.mkstemp(
            prefix="reporte_asistencia_", suffix=".pdf"
        )
        os.close(descriptor)

        try:
            self._construir_pdf(ruta_temp, filas, etiqueta)
            drive = self._obtener_drive()
            if drive is None:
                return None
            enlace_drive = drive.subir_archivo(
                ruta_temp,
                nombre_academia=subcarpeta,
                nombre_remoto=nombre_reporte,
                reutilizar_si_existe=True,
                publico=False,
            )
            if not enlace_drive:
                return None

            return {
                "nombre": nombre_reporte,
                "enlace": enlace_drive,
            }
        finally:
            try:
                if os.path.exists(ruta_temp):
                    os.remove(ruta_temp)
            except OSError:
                pass

    @staticmethod
    def _extraer_campos_fila(fila):
        if isinstance(fila, dict):
            return {
                "fecha": str(fila.get("fecha", ""))[:10],
                "momento": str(fila.get("momento", "")).strip(),
                "docente": str(fila.get("docente", "")).strip(),
                "estatus": str(fila.get("estatus", "")).strip(),
                "minutos": str(fila.get("minutos_retardo", 0) or 0),
                "motivo": str(fila.get("motivo_justificacion", "") or "Sin motivo").strip(),
            }
        return {
            "fecha": str(fila[0])[:10],
            "momento": str(fila[3]).strip(),
            "docente": str(fila[4]).strip(),
            "estatus": str(fila[5]).strip(),
            "minutos": str(fila[6] or 0),
            "motivo": str(fila[7] or "Sin motivo").strip(),
        }

    @staticmethod
    def _crear_tabla_momento(
        titulo_momento,
        filas_momento,
        estilo_seccion,
        estilo_header_tabla,
        estilo_celda,
    ):
        elementos_momento = [
            Paragraph(titulo_momento, estilo_seccion),
            Spacer(1, 0.15 * cm),
        ]

        if not filas_momento:
            tabla_vacia = Table(
                [["Sin registros capturados en este momento de la sesión."]],
                colWidths=[18.5 * cm],
            )
            tabla_vacia.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F7F8F2")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#4B5548")),
                    ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Oblique"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#D2D8C8")),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ])
            )
            elementos_momento.append(tabla_vacia)
            elementos_momento.append(Spacer(1, 0.35 * cm))
            return elementos_momento

        datos_tabla = [[
            Paragraph("Fecha", estilo_header_tabla),
            Paragraph("Docente", estilo_header_tabla),
            Paragraph("Estatus", estilo_header_tabla),
            Paragraph("Min.", estilo_header_tabla),
            Paragraph("Motivo / Justificación", estilo_header_tabla),
        ]]

        for item in filas_momento:
            datos_tabla.append([
                Paragraph(item["fecha"], estilo_celda),
                Paragraph(item["docente"], estilo_celda),
                Paragraph(f"<b>{item['estatus']}</b>", estilo_celda),
                Paragraph(item["minutos"], estilo_celda),
                Paragraph(item["motivo"], estilo_celda),
            ])

        tabla = Table(
            datos_tabla,
            colWidths=[2.3 * cm, 6.2 * cm, 2.6 * cm, 1.4 * cm, 6.0 * cm],
            repeatRows=1,
        )
        tabla.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E3A2E")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (2, 0), (3, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F8F2")]),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D2D8C8")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ])
        )
        elementos_momento.append(tabla)
        elementos_momento.append(Spacer(1, 0.35 * cm))
        return elementos_momento

    def _construir_pdf(self, ruta_pdf, filas, etiqueta):
        doc = SimpleDocTemplate(
            ruta_pdf,
            pagesize=letter,
            leftMargin=1.5 * cm,
            rightMargin=1.5 * cm,
            topMargin=1.5 * cm,
            bottomMargin=1.5 * cm,
            title="Reporte de Asistencia - Alas",
            author="CBTF No. 4 - Sistema Alas",
        )

        estilos = getSampleStyleSheet()
        estilo_titulo = ParagraphStyle(
            "TituloAlas",
            parent=estilos["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=15,
            textColor=colors.HexColor("#1E3A2E"),
            spaceAfter=2,
        )
        estilo_subtitulo = ParagraphStyle(
            "SubtituloAlas",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=9.5,
            textColor=colors.HexColor("#4B5548"),
            spaceAfter=4,
        )
        estilo_seccion = ParagraphStyle(
            "SeccionMomentoAlas",
            parent=estilos["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=colors.HexColor("#4A3912"),
            spaceAfter=2,
        )
        estilo_celda = ParagraphStyle(
            "CeldaAlas",
            parent=estilos["Normal"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=10.5,
            textColor=colors.HexColor("#1F261E"),
        )
        estilo_header_tabla = ParagraphStyle(
            "HeaderTablaAlas",
            parent=estilos["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.5,
            leading=10.5,
            textColor=colors.white,
        )

        elementos = []

        primera = filas[0] if isinstance(filas[0], dict) else {}
        academia = primera.get("nombre_academia") or "Todas las Academias"
        tipo_sesion = primera.get("tipo_sesion") or "Sesión"
        fecha_emision = datetime.now().strftime("%Y-%m-%d %H:%M")

        ruta_logo = _ruta_recurso(os.path.join("assets", "logo_CBTF.png"))
        celda_logo = ""
        if os.path.exists(ruta_logo):
            celda_logo = RLImage(ruta_logo, width=1.65 * cm, height=1.65 * cm)

        bloque_texto_encabezado = [
            Paragraph("ALAS · REPORTE OFICIAL DE ASISTENCIA", estilo_titulo),
            Paragraph(
                f"<b>Plantel:</b> Centro de Bachillerato Tecnológico Forestal No. 4 &nbsp;|&nbsp; "
                f"<b>Academia:</b> {academia}",
                estilo_subtitulo,
            ),
            Paragraph(
                f"<b>Sesión:</b> {tipo_sesion} &nbsp;|&nbsp; "
                f"<b>Filtro / Fecha:</b> {etiqueta} &nbsp;|&nbsp; "
                f"<b>Emitido:</b> {fecha_emision}",
                estilo_subtitulo,
            ),
        ]

        tabla_encabezado = Table(
            [[celda_logo, bloque_texto_encabezado]],
            colWidths=[2.0 * cm, 16.5 * cm],
        )
        tabla_encabezado.setStyle(
            TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F4F5EE")),
                ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#C9D1BC")),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
            ])
        )
        elementos.append(tabla_encabezado)
        elementos.append(Spacer(1, 0.35 * cm))

        filas_normalizadas = [self._extraer_campos_fila(f) for f in filas]

        total = len(filas_normalizadas)
        presentes = sum(1 for f in filas_normalizadas if f["estatus"] == "Presente")
        ausentes = sum(1 for f in filas_normalizadas if f["estatus"] == "Ausente")
        retardos = sum(1 for f in filas_normalizadas if f["estatus"] == "Retardo")
        justificados = sum(1 for f in filas_normalizadas if f["estatus"] == "Justificado")

        tabla_resumen = Table(
            [[
                f"Total registros: {total}",
                f"Presentes: {presentes}",
                f"Ausentes: {ausentes}",
                f"Retardos: {retardos}",
                f"Justificados: {justificados}",
            ]],
            colWidths=[3.7 * cm, 3.7 * cm, 3.7 * cm, 3.7 * cm, 3.7 * cm],
        )
        tabla_resumen.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#E7DEC3")),
                ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#4A3912")),
                ("FONTNAME", (0, 0), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#B89B5E")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#C8B482")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ])
        )
        elementos.append(tabla_resumen)
        elementos.append(Spacer(1, 0.4 * cm))

        grupos = {m: [] for m in ORDEN_MOMENTOS}
        for item in filas_normalizadas:
            momento = item["momento"]
            if momento in grupos:
                grupos[momento].append(item)

        for momento in ORDEN_MOMENTOS:
            elementos.extend(
                self._crear_tabla_momento(
                    titulo_momento=f"{momento.upper()} ({len(grupos[momento])})",
                    filas_momento=grupos[momento],
                    estilo_seccion=estilo_seccion,
                    estilo_header_tabla=estilo_header_tabla,
                    estilo_celda=estilo_celda,
                )
            )

        doc.build(elementos)