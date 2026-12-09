from models.database_connection import Database_connection


_CONSULTA_ACADEMIAS_CON_ID = """
    SELECT id_academia, nombre_academia
    FROM "CBTF".academias
    ORDER BY id_academia ASC;
"""

_CONSULTA_AVISOS = """
    SELECT a.id_aviso, a.titulo, a.emisor,
           a.fecha_evento, a.contenido AS detalle, a.fecha_publicacion,
           COALESCE(ac.nombre_academia, a.destinatario_texto, 'General') AS destinatario
    FROM "CBTF".avisos a
    LEFT JOIN "CBTF".academias ac ON a.id_academia_destinatario = ac.id_academia
    ORDER BY a.fecha_publicacion DESC, a.id_aviso DESC;
"""

_CONSULTA_MATERIALES = """
    SELECT m.id_material, m.nombre, m.id_catalogo,
           COALESCE(ac.nombre_academia, c.nombre_catalogo, 'General') AS categoria,
           m.descripcion, m.enlace, m.fecha_registro AS fecha_publicacion,
           m.id_academia_destinatario
    FROM "CBTF".materiales m
    LEFT JOIN "CBTF".catalogo c ON m.id_catalogo = c.id_catalogo
    LEFT JOIN "CBTF".academias ac ON m.id_academia_destinatario = ac.id_academia
    ORDER BY m.fecha_registro DESC, m.id_material DESC;
"""


class AvisosMaterialesModel:
    def __init__(self):
        self.db = Database_connection()

    def obtener_avisos(self):
        return self.db.ejecutar_consulta(_CONSULTA_AVISOS) or []

    def obtener_materiales(self):
        return self.db.ejecutar_consulta(_CONSULTA_MATERIALES) or []

    def obtener_datos_completos(self):
        resultados = self.db.ejecutar_consultas([
            _CONSULTA_ACADEMIAS_CON_ID,
            _CONSULTA_AVISOS,
            _CONSULTA_MATERIALES,
        ])
        if not resultados or len(resultados) != 3:
            return (
                self.db.ejecutar_consulta(_CONSULTA_ACADEMIAS_CON_ID) or [],
                self.obtener_avisos(),
                self.obtener_materiales(),
            )
        return resultados[0] or [], resultados[1] or [], resultados[2] or []

    def crear_aviso(self, titulo, emisor, fecha_evento, contenido, id_usuario=1,
                    id_academia_destinatario=None, destinatario_texto=None):
        def operacion(cursor):
            cursor.execute(
                'SELECT COALESCE(MAX(id_aviso), 0) + 1 AS next_id FROM "CBTF".avisos;'
            )
            res_max = cursor.fetchone()
            next_id = res_max['next_id'] if isinstance(res_max, dict) else res_max[0]

            cursor.execute(
                """
                INSERT INTO "CBTF".avisos
                    (id_aviso, titulo, emisor, fecha_evento, contenido, id_usuario,
                     fecha_publicacion, id_academia_destinatario, destinatario_texto)
                VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, %s, %s);
                """,
                (next_id, titulo, emisor, fecha_evento, contenido,
                 id_usuario, id_academia_destinatario, destinatario_texto),
            )
            return True

        return bool(self.db.ejecutar_transaccion(operacion))

    def crear_material(self, nombre, id_catalogo, descripcion, enlace=None,
                       id_usuario=1, id_academia_destinatario=None):
        nombre_limpio = str(nombre or "").strip()
        if not nombre_limpio:
            return False

        descripcion_limpia = str(descripcion or "").strip()
        enlace_limpio = str(enlace).strip() if enlace and str(enlace).strip() else None

        def operacion(cursor):
            cursor.execute(
                'SELECT COALESCE(MAX(id_material), 0) + 1 AS next_id FROM "CBTF".materiales;'
            )
            res_max = cursor.fetchone()
            next_id = res_max['next_id'] if isinstance(res_max, dict) else res_max[0]

            cursor.execute(
                """
                INSERT INTO "CBTF".materiales
                    (id_material, nombre, id_catalogo, descripcion, enlace, id_usuario,
                     fecha_registro, id_academia_destinatario)
                VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, %s);
                """,
                (next_id, nombre_limpio, id_catalogo, descripcion_limpia,
                 enlace_limpio, id_usuario, id_academia_destinatario),
            )
            return True

        return bool(self.db.ejecutar_transaccion(operacion))

    def crear_materiales(self, lista_materiales, id_usuario=1, id_academia_destinatario=None,
                         id_catalogo=1):
        if not lista_materiales:
            return 0

        def operacion(cursor):
            cursor.execute(
                'SELECT COALESCE(MAX(id_material), 0) AS max_id FROM "CBTF".materiales;'
            )
            res_max = cursor.fetchone()
            max_id = res_max['max_id'] if isinstance(res_max, dict) else res_max[0]

            query = """
                INSERT INTO "CBTF".materiales
                    (id_material, nombre, id_catalogo, descripcion, enlace, id_usuario,
                     fecha_registro, id_academia_destinatario)
                VALUES (%s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, %s);
            """
            insertados = 0
            for indice, item in enumerate(lista_materiales, start=1):
                nombre, descripcion, enlace = item
                nombre_limpio = str(nombre or "").strip()
                if not nombre_limpio:
                    continue
                descripcion_limpia = str(descripcion or "").strip()
                enlace_limpio = str(enlace).strip() if enlace and str(enlace).strip() else None
                cursor.execute(
                    query,
                    (max_id + indice, nombre_limpio, id_catalogo, descripcion_limpia,
                     enlace_limpio, id_usuario, id_academia_destinatario)
                )
                insertados += 1
            return insertados

        resultado = self.db.ejecutar_transaccion(operacion)
        return int(resultado) if resultado else 0

    def actualizar_aviso(self, id_aviso, titulo, emisor, fecha_evento, contenido,
                         id_academia_destinatario=None, destinatario_texto=None):
        def operacion(cursor):
            cursor.execute(
                """
                UPDATE "CBTF".avisos
                SET titulo = %s,
                    emisor = %s,
                    fecha_evento = %s,
                    contenido = %s,
                    id_academia_destinatario = %s,
                    destinatario_texto = %s
                WHERE id_aviso = %s;
                """,
                (titulo, emisor, fecha_evento, contenido,
                 id_academia_destinatario, destinatario_texto, id_aviso)
            )
            return cursor.rowcount > 0

        return bool(self.db.ejecutar_transaccion(operacion))

    def actualizar_material(self, id_material, nombre, id_catalogo, descripcion,
                            enlace=None, id_academia_destinatario=None):
        nombre_limpio = str(nombre or "").strip()
        if not id_material or not nombre_limpio:
            return False

        descripcion_limpia = str(descripcion or "").strip()
        enlace_limpio = str(enlace).strip() if enlace and str(enlace).strip() else None

        def operacion(cursor):
            cursor.execute(
                """
                UPDATE "CBTF".materiales
                SET nombre = %s,
                    id_catalogo = %s,
                    descripcion = %s,
                    enlace = %s,
                    id_academia_destinatario = %s
                WHERE id_material = %s;
                """,
                (nombre_limpio, id_catalogo, descripcion_limpia,
                 enlace_limpio, id_academia_destinatario, id_material)
            )
            return cursor.rowcount > 0

        return bool(self.db.ejecutar_transaccion(operacion))

    def obtener_material(self, id_material):
        query = """
            SELECT id_material, nombre, enlace
            FROM "CBTF".materiales
            WHERE id_material = %s;
        """
        resultado = self.db.ejecutar_consulta(query, (id_material,))
        return resultado[0] if resultado else None

    def eliminar_aviso(self, id_aviso):
        def operacion(cursor):
            cursor.execute(
                'DELETE FROM "CBTF".avisos WHERE id_aviso = %s',
                (id_aviso,),
            )
            return True

        return bool(self.db.ejecutar_transaccion(operacion))

    def eliminar_material(self, id_material):
        def operacion(cursor):
            cursor.execute(
                'DELETE FROM "CBTF".materiales WHERE id_material = %s',
                (id_material,),
            )
            return True

        return bool(self.db.ejecutar_transaccion(operacion))