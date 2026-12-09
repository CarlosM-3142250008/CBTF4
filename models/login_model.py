from models.database_connection import Database_connection
from models.seguridad import crear_hash, necesita_rehash, verificar_password


class LoginModel:
    def __init__(self):
        self.db = Database_connection()

    def verificar_credenciales(self, usuario, password):
        """Valida la contraseña sin enviarla nunca dentro de una consulta SQL.

        La contraseña se compara en Python contra el hash PBKDF2 guardado. Si
        la cuenta todavía tiene una contraseña legada en texto plano, se acepta
        una vez y se reemplaza por su hash en la misma operación de login.
        """
        query = """
            SELECT u.id_usuario, u.nombre, u.ape_pat, u.ape_mat, u.id_rol,
                   r.rol, u.usuario, u.pass_hash
            FROM "CBTF".usuarios u
            JOIN "CBTF".roles r ON u.id_rol = r.id_rol
            WHERE u.usuario = %s
            LIMIT 1;
        """
        resultado = self.db.ejecutar_consulta(query, (usuario,))
        if not resultado:
            return None

        user_data = resultado[0]
        if isinstance(user_data, dict):
            id_usr = user_data.get("id_usuario")
            nom = user_data.get("nombre", "")
            ape = user_data.get("ape_pat", "")
            usr_name = user_data.get("usuario", "")
            id_rol = user_data.get("id_rol")
            rol_nombre = user_data.get("rol", "Docente")
            almacenado = user_data.get("pass_hash")
        else:
            id_usr = user_data[0]
            nom = user_data[1]
            ape = user_data[2]
            id_rol = user_data[4]
            rol_nombre = user_data[5]
            usr_name = user_data[6]
            almacenado = user_data[7] if len(user_data) > 7 else None

        if not verificar_password(password, almacenado):
            return None

        if necesita_rehash(almacenado) and id_usr is not None:
            try:
                self._actualizar_hash_password(id_usr, crear_hash(password))
            except ValueError:
                pass

        nombre_completo = f"{nom} {ape}".strip()

        return {
            "id_usuario": id_usr,
            "nombre": nombre_completo,
            "usuario": usr_name,
            "id_rol": id_rol,
            "rol": rol_nombre,
            "ape_pat": ape,
        }

    def _actualizar_hash_password(self, id_usuario, nuevo_hash):
        """Migra una contraseña legada; un fallo no impide el inicio de sesión."""

        def operacion(cursor):
            cursor.execute(
                'UPDATE "CBTF".usuarios SET pass_hash = %s WHERE id_usuario = %s;',
                (nuevo_hash, id_usuario),
            )
            return cursor.rowcount > 0

        try:
            return bool(self.db.ejecutar_transaccion(operacion))
        except Exception as error:
            print(f"--> No se pudo migrar el hash de la contraseña: {error}")
            return False
