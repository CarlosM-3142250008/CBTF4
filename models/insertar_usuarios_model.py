from models.database_connection import Database_connection


class UsuarioGestionModel:
    def __init__(self):
        self.db = Database_connection()

    def obtener_roles(self):
        query = 'SELECT id_rol, rol FROM "CBTF".roles ORDER BY id_rol ASC;'
        return self.db.ejecutar_consulta(query) or []

    def obtener_todos_los_usuarios(self):
        """Consulta todos los usuarios registrados con el nombre de su rol."""
        query = """
            SELECT u.id_usuario, u.nombre, u.ape_pat, u.ape_mat, u.usuario,
                   u.pass_hash, r.rol
            FROM "CBTF".usuarios u
            JOIN "CBTF".roles r ON u.id_rol = r.id_rol
            ORDER BY u.id_usuario DESC;
        """
        return self.db.ejecutar_consulta(query) or []

    def existe_nombre_usuario(self, usuario_str, excluir_id_usuario=None):
        if excluir_id_usuario is not None:
            query = 'SELECT id_usuario FROM "CBTF".usuarios WHERE usuario = %s AND id_usuario <> %s;'
            res = self.db.ejecutar_consulta(query, (usuario_str, excluir_id_usuario))
        else:
            query = 'SELECT id_usuario FROM "CBTF".usuarios WHERE usuario = %s;'
            res = self.db.ejecutar_consulta(query, (usuario_str,))
        return len(res) > 0 if res else False

    def registrar_usuario(self, nombre, ape_pat, ape_mat, usuario, pass_hash, id_rol):
        def operacion(cursor):
            # El id máximo se calcula dentro de la misma transacción del
            # INSERT para que no compita con otra alta simultánea.
            cursor.execute(
                'SELECT COALESCE(MAX(id_usuario), 0) + 1 AS next_id FROM "CBTF".usuarios;'
            )
            res_id = cursor.fetchone()
            next_id = res_id['next_id']

            cursor.execute(
                """
                INSERT INTO "CBTF".usuarios (id_usuario, id_rol, nombre, ape_pat, ape_mat, pass_hash, usuario)
                VALUES (%s, %s, %s, %s, %s, %s, %s);
                """,
                (next_id, id_rol, nombre, ape_pat, ape_mat, pass_hash, usuario),
            )
            return True

        return bool(self.db.ejecutar_transaccion(operacion))

    def actualizar_usuario(self, id_usuario, nombre, ape_pat, ape_mat, usuario, id_rol, pass_hash=None):
        """Actualiza los datos de un usuario existente; conserva su contraseña si pass_hash es None o vacío."""
        def operacion(cursor):
            if pass_hash:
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
                params = (nombre, ape_pat, ape_mat, usuario, id_rol, pass_hash, id_usuario)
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
                params = (nombre, ape_pat, ape_mat, usuario, id_rol, id_usuario)

            cursor.execute(query_update, params)
            return cursor.rowcount > 0

        return bool(self.db.ejecutar_transaccion(operacion))

    def eliminar_usuario(self, id_usuario):
        """Elimina un usuario por su ID. Devuelve True si se eliminó al menos un registro."""
        def operacion(cursor):
            cursor.execute(
                'DELETE FROM "CBTF".usuarios WHERE id_usuario = %s;',
                (id_usuario,),
            )
            return cursor.rowcount > 0

        return bool(self.db.ejecutar_transaccion(operacion))