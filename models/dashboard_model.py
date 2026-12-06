from models.database_connection import Database_connection


_CONSULTA_KPIS = """
    SELECT
        (
            SELECT fecha_hora_inicio
            FROM "CBTF".convocatorias
            WHERE fecha_hora_inicio >= CURRENT_TIMESTAMP
            ORDER BY fecha_hora_inicio ASC
            LIMIT 1
        ) AS proxima_sesion,
        (
            (SELECT COUNT(*) FROM "CBTF".avisos) +
            (SELECT COUNT(*) FROM "CBTF".materiales)
        ) AS total_registros,
        COALESCE(
            (
                SELECT (
                    COUNT(*) FILTER (WHERE estatus = 'Presente') * 100
                ) / NULLIF(COUNT(*), 0)
                FROM "CBTF".asistencias
            ),
            100
        ) AS porcentaje_asistencia;
"""

_CONSULTA_CONVOCATORIAS_RECIENTES = """
    SELECT c.id_convocatoria, c.tipo_sesion AS tipo, a.nombre_academia AS academia,
           c.fecha_hora_inicio AS fecha_hora, c.fecha_publicacion, c.orden_dia
    FROM "CBTF".convocatorias c
    JOIN "CBTF".academias a ON c.id_academia = a.id_academia
    WHERE DATE_TRUNC('month', c.fecha_hora_inicio) >= DATE_TRUNC('month', CURRENT_DATE)
    ORDER BY c.fecha_publicacion DESC, c.id_convocatoria DESC;
"""

_CONSULTA_AVISOS_RECIENTES = """
    SELECT a.id_aviso, a.titulo, a.emisor, a.fecha_evento,
           a.fecha_publicacion, a.contenido AS detalle
    FROM "CBTF".avisos a
    ORDER BY a.fecha_publicacion DESC, a.id_aviso DESC;
"""


class DashboardModel:
    def __init__(self):
        self.db = Database_connection()

    @staticmethod
    def _formatear_kpis(fila):
        fila = fila or {}
        total_pendientes = fila.get('total_registros') or 0
        porcentaje = fila.get('porcentaje_asistencia')
        if porcentaje is None:
            porcentaje = 100

        return {
            "proxima_sesion": fila.get('proxima_sesion'),
            "avisos_pendientes": total_pendientes,
            "porcentaje_asistencia": f"{int(porcentaje)}%"
        }

    def obtener_kpis(self):
        """Obtiene los valores de las 3 tarjetas en una sola consulta."""
        res = self.db.ejecutar_consulta(_CONSULTA_KPIS)
        return self._formatear_kpis(res[0] if res else {})

    def obtener_convocatorias_recientes(self):
        """Obtiene las convocatorias del mes actual en adelante ordenadas por publicación."""
        return self.db.ejecutar_consulta(_CONSULTA_CONVOCATORIAS_RECIENTES) or []

    def obtener_avisos_recientes(self):
        """Obtiene los avisos ordenados por fecha de publicación."""
        return self.db.ejecutar_consulta(_CONSULTA_AVISOS_RECIENTES) or []

    def obtener_datos_panel(self):
        """Trae KPIs, convocatorias y avisos en un solo viaje de red."""
        resultados = self.db.ejecutar_consultas([
            _CONSULTA_KPIS,
            _CONSULTA_CONVOCATORIAS_RECIENTES,
            _CONSULTA_AVISOS_RECIENTES,
        ])
        if not resultados or len(resultados) != 3:
            # Respaldo: si el lote falla, se conserva el comportamiento
            # anterior consultando cada bloque por separado.
            return (
                self.obtener_kpis(),
                self.obtener_convocatorias_recientes(),
                self.obtener_avisos_recientes(),
            )

        filas_kpis = resultados[0][0] if resultados[0] else {}
        return (
            self._formatear_kpis(filas_kpis),
            resultados[1] or [],
            resultados[2] or [],
        )
