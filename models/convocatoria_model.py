from models.database_connection import Database_connection


_CONSULTA_ACADEMIAS = """
    SELECT nombre_academia
    FROM "CBTF".academias
    ORDER BY id_academia ASC;
"""

_CONSULTA_CONVOCATORIAS_ACTIVAS = """
    SELECT c.id_convocatoria, c.tipo_sesion AS tipo, a.nombre_academia AS academia,
           c.fecha_hora_inicio AS fecha_hora, c.fecha_publicacion,
           c.orden_dia, c.documento_oficial
    FROM "CBTF".convocatorias c
    JOIN "CBTF".academias a ON c.id_academia = a.id_academia
    WHERE DATE_TRUNC('month', c.fecha_hora_inicio) >= DATE_TRUNC('month', CURRENT_DATE)
    ORDER BY c.fecha_publicacion DESC, c.id_convocatoria DESC;
"""

_CONSULTA_CONVOCATORIAS_HISTORIA = """
    SELECT c.id_convocatoria, c.tipo_sesion AS tipo, a.nombre_academia AS academia,
           c.fecha_hora_inicio AS fecha_hora, c.fecha_publicacion,
           c.orden_dia, c.documento_oficial
    FROM "CBTF".convocatorias c
    JOIN "CBTF".academias a ON c.id_academia = a.id_academia
    WHERE DATE_TRUNC('month', c.fecha_hora_inicio) < DATE_TRUNC('month', CURRENT_DATE)
    ORDER BY c.fecha_hora_inicio DESC, c.id_convocatoria DESC;
"""


class ConvocatoriaModel:
    def __init__(self):
        self.db = Database_connection()

    def obtener_lista_academias(self):
        """Devuelve los nombres de todas las academias registradas en PostgreSQL."""
        res = self.db.ejecutar_consulta(_CONSULTA_ACADEMIAS) or []
        return [r["nombre_academia"] for r in res]

    def obtener_academias_con_id(self):
        """Devuelve id y nombre de las academias para mapear los desplegables."""
        query = 'SELECT id_academia, nombre_academia FROM "CBTF".academias ORDER BY id_academia ASC;'
        return self.db.ejecutar_consulta(query) or []

    def obtener_id_academia_por_nombre(self, nombre_academia):
        if not nombre_academia:
            return None
        query = 'SELECT id_academia FROM "CBTF".academias WHERE nombre_academia = %s;'
        res = self.db.ejecutar_consulta(query, (nombre_academia,))
        return res[0]["id_academia"] if res else None

    def obtener_id_academia_opcional(self, nombre_academia):
        """Devuelve el id de la academia o None si no es una academia válida."""
        return self.obtener_id_academia_por_nombre(nombre_academia)

    def obtener_convocatorias(self):
        """Convocatorias activas del mes en curso y meses futuros."""
        return self.db.ejecutar_consulta(_CONSULTA_CONVOCATORIAS_ACTIVAS) or []

    def obtener_historia_convocatorias(self):
        """Convocatorias archivadas de meses anteriores al mes actual."""
        return self.db.ejecutar_consulta(_CONSULTA_CONVOCATORIAS_HISTORIA) or []

    def obtener_datos_lista(self):
        """Academias, convocatorias activas e historia en un solo viaje."""
        resultados = self.db.ejecutar_consultas([
            _CONSULTA_ACADEMIAS,
            _CONSULTA_CONVOCATORIAS_ACTIVAS,
            _CONSULTA_CONVOCATORIAS_HISTORIA,
        ])
        if not resultados or len(resultados) != 3:
            return (
                self.obtener_lista_academias(),
                self.obtener_convocatorias(),
                self.obtener_historia_convocatorias(),
            )

        academias = [r["nombre_academia"] for r in (resultados[0] or [])]
        return academias, resultados[1] or [], resultados[2] or []

    def crear_convocatoria(self, tipo_sesion, id_academia, fecha_hora_inicio, orden_dia, documento_oficial=""):
        if not id_academia:
            return False

        def operacion(cursor):
            # El id se calcula dentro de la misma transacción del INSERT.
            cursor.execute(
                'SELECT COALESCE(MAX(id_convocatoria), 0) + 1 AS next_id FROM "CBTF".convocatorias;'
            )
            res_max = cursor.fetchone()
            next_id = res_max["next_id"]

            cursor.execute(
                """
                INSERT INTO "CBTF".convocatorias
                    (id_convocatoria, tipo_sesion, id_academia, fecha_hora_inicio,
                     orden_dia, documento_oficial, fecha_publicacion)
                VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP);
                """,
                (next_id, tipo_sesion, id_academia, fecha_hora_inicio, orden_dia, documento_oficial),
            )
            return True

        return bool(self.db.ejecutar_transaccion(operacion))

    def actualizar_convocatoria(
        self,
        id_convocatoria,
        tipo_sesion,
        id_academia,
        fecha_hora_inicio,
        orden_dia,
        documento_oficial="",
    ):
        """Actualiza una convocatoria existente conservando su fecha de publicación."""
        if not id_academia:
            return False

        def operacion(cursor):
            cursor.execute(
                """
                UPDATE "CBTF".convocatorias
                SET tipo_sesion = %s,
                    id_academia = %s,
                    fecha_hora_inicio = %s,
                    orden_dia = %s,
                    documento_oficial = %s
                WHERE id_convocatoria = %s;
                """,
                (
                    tipo_sesion,
                    id_academia,
                    fecha_hora_inicio,
                    orden_dia,
                    documento_oficial,
                    id_convocatoria,
                ),
            )
            return cursor.rowcount > 0

        return bool(self.db.ejecutar_transaccion(operacion))

    def eliminar_convocatoria(self, id_convocatoria):
        def operacion(cursor):
            cursor.execute(
                'DELETE FROM "CBTF".convocatorias WHERE id_convocatoria = %s',
                (id_convocatoria,),
            )
            return cursor.rowcount > 0

        return bool(self.db.ejecutar_transaccion(operacion))