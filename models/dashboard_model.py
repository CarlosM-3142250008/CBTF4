from models.database_connection import Database_connection


class DashboardModel:
    def __init__(self):
        self.db = Database_connection()

    def obtener_kpis(self):
        """Obtiene los valores de las 3 tarjetas en una sola consulta."""
        query = """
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
        res = self.db.ejecutar_consulta(query)
        fila = res[0] if res else {}

        total_pendientes = fila.get('total_registros') or 0
        porcentaje = fila.get('porcentaje_asistencia')
        if porcentaje is None:
            porcentaje = 100

        return {
            "proxima_sesion": fila.get('proxima_sesion'),
            "avisos_pendientes": total_pendientes,
            "porcentaje_asistencia": f"{int(porcentaje)}%"
        }

    def obtener_convocatorias_recientes(self):
        """Obtiene las convocatorias del mes actual en adelante ordenadas por publicación."""
        query = """
            SELECT c.id_convocatoria, c.tipo_sesion AS tipo, a.nombre_academia AS academia,
                   c.fecha_hora_inicio AS fecha_hora, c.fecha_publicacion, c.orden_dia
            FROM "CBTF".convocatorias c
            JOIN "CBTF".academias a ON c.id_academia = a.id_academia
            WHERE DATE_TRUNC('month', c.fecha_hora_inicio) >= DATE_TRUNC('month', CURRENT_DATE)
            ORDER BY c.fecha_publicacion DESC, c.id_convocatoria DESC;
        """
        return self.db.ejecutar_consulta(query) or []

    def obtener_avisos_recientes(self):
        """Obtiene los avisos ordenados por fecha de publicación."""
        query = """
            SELECT a.id_aviso, a.titulo, a.emisor, a.fecha_evento,
                   a.fecha_publicacion, a.contenido AS detalle
            FROM "CBTF".avisos a
            ORDER BY a.fecha_publicacion DESC, a.id_aviso DESC;
        """
        return self.db.ejecutar_consulta(query) or []