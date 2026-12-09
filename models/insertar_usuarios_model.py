from models.database_connection import Database_connection
from models.seguridad import crear_hash, es_hash


class UsuarioGestionModel:
    def __init__(self):
        self.db = Database_connection()

    def obtener_roles(self):
        query = 'SELECT id_rol, rol FROM "CBTF".roles ORDER BY id_rol ASC;'
        return self.db.ejecutar_consulta(query) or []

    def _existe_rol(self, cursor, id_rol):
        cursor.execute(
            'SELECT 1 FROM "CBTF".roles WHERE id_rol = %s LIMIT 1;',
            (id_rol,),
        )
        return cursor.fetchone() is not None

    def obtener_todos_los_usuarios(self):
        query = """
            SELECT u.id_usuario, u.nombre, u.ape_pat, u.ape_mat, u.usuario,
                   r.rol
            FROM "CBTF".usuarios u
            JOIN "CBTF".roles r ON u.id_rol = r.id_rol
            ORDER BY u.id_usuario DESC;
        """
        return self.db.ejecutar_consulta(query) or []

    def existe_nombre_usuario(self, usuario_str, excluir_id_usuario=None):
        limpio = str(usuario_str or "").strip()
        if not limpio:
            return False

        if excluir_id_usuario is not None:
            query = """
                SELECT id_usuario
                FROM "CBTF".usuarios
                WHERE LOWER(usuario) = LOWER(%s)
                  AND id_usuario <> %s
                LIMIT 1;
            """
            res = self.db.ejecutar_consulta(query, (limpio, excluir_id_usuario))
        else:
            query = """
                SELECT id_usuario
                FROM "CBTF".usuarios
                WHERE LOWER(usuario) = LOWER(%s)
                LIMIT 1;
            """
            res = self.db.ejecutar_consulta(query, (limpio,))
        return bool(res)

    def registrar_usuario(self, nombre, ape_pat, ape_mat, usuario, pass_hash, id_rol):
        nombre_limpio = str(nombre or "").strip()
        pat_limpio = str(ape_pat or "").strip()
        mat_limpio = str(ape_mat or "").strip()
        usuario_limpio = str(usuario or "").strip()
        pass_limpio = str(pass_hash or "").strip()
        if pass_limpio and not es_hash(pass_limpio):
            pass_limpio = crear_hash(pass_limpio)

        if not nombre_limpio or not pat_limpio or not usuario_limpio or not pass_limpio or not id_rol:
            return False

        def operacion(cursor):
            if not self._existe_rol(cursor, id_rol):
                return False

            cursor.execute(
                """
                SELECT 1
                FROM "CBTF".usuarios
                WHERE LOWER(usuario) = LOWER(%s)
                LIMIT 1;
                """,
                (usuario_limpio,),
            )
            if cursor.fetchone() is not None:
                return False

            cursor.execute(
                'SELECT COALESCE(MAX(id_usuario), 0) + 1 AS next_id FROM "CBTF".usuarios;'
            )
            res_id = cursor.fetchone()
            next_id = res_id["next_id"] if isinstance(res_id, dict) else res_id[0]

            cursor.execute(
                """
                INSERT INTO "CBTF".usuarios (id_usuario, id_rol, nombre, ape_pat, ape_mat, pass_hash, usuario)
                VALUES (%s, %s, %s, %s, %s, %s, %s);
                """,
                (
                    next_id,
                    id_rol,
                    nombre_limpio,
                    pat_limpio,
                    mat_limpio,
                    pass_limpio,
                    usuario_limpio,
                ),
            )
            return True

        return bool(self.db.ejecutar_transaccion(operacion))

    def actualizar_usuario(self, id_usuario, nombre, ape_pat, ape_mat, usuario, id_rol, pass_hash=None):
        nombre_limpio = str(nombre or "").strip()
        pat_limpio = str(ape_pat or "").strip()
        mat_limpio = str(ape_mat or "").strip()
        usuario_limpio = str(usuario or "").strip()
        pass_final = str(pass_hash or "").strip()
        if pass_final and not es_hash(pass_final):
            pass_final = crear_hash(pass_final)

        if not id_usuario or not nombre_limpio or not pat_limpio or not usuario_limpio or not id_rol:
            return False

        def operacion(cursor):
            if not self._existe_rol(cursor, id_rol):
                return False

            cursor.execute(
                """
                SELECT 1
                FROM "CBTF".usuarios
                WHERE LOWER(usuario) = LOWER(%s)
                  AND id_usuario <> %s
                LIMIT 1;
                """,
                (usuario_limpio, id_usuario),
            )
            if cursor.fetchone() is not None:
                return False

            if pass_final:
                query_update = """
                    UPDATE "CBTF".usuarios
                    SET nombre = %s,
                        ape_pat = %s,
                        ape_mat = %s,
                        usuario = %s,
                        id_rol = %s,
                        pass_hash = %s
                    WHERE id_usuario = %s;
                """
                params = (
                    nombre_limpio,
                    pat_limpio,
                    mat_limpio,
                    usuario_limpio,
                    id_rol,
                    pass_final,
                    id_usuario,
                )
            else:
                query_update = """
                    UPDATE "CBTF".usuarios
                    SET nombre = %s,
                        ape_pat = %s,
                        ape_mat = %s,
                        usuario = %s,
                        id_rol = %s
                    WHERE id_usuario = %s;
                """
                params = (
                    nombre_limpio,
                    pat_limpio,
                    mat_limpio,
                    usuario_limpio,
                    id_rol,
                    id_usuario,
                )

            cursor.execute(query_update, params)
            return cursor.rowcount > 0

        return bool(self.db.ejecutar_transaccion(operacion))

    def eliminar_usuario(self, id_usuario):
        if not id_usuario:
            return False

        def operacion(cursor):
            cursor.execute(
                'DELETE FROM "CBTF".usuarios WHERE id_usuario = %s;',
                (id_usuario,),
            )
            return cursor.rowcount > 0

        return bool(self.db.ejecutar_transaccion(operacion))