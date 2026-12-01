import atexit
import threading

import psycopg
from psycopg.rows import dict_row
from models.config import db_config


class Database_connection:
    """Acceso centralizado a PostgreSQL.

    Las lecturas reutilizan una sola conexión compartida y serializada con
    un lock. Las escrituras siguen usando ``get_connection`` para conservar
    sus transacciones independientes.
    """

    _conexion_lectura = None
    _lock_lectura = threading.Lock()

    def __init__(self):
        self.config = db_config

    def get_connection(self):
        try:
            conexion = psycopg.connect(
                host=self.config.get('host', 'localhost'),
                user=self.config.get('user', 'postgres'),
                password=str(self.config.get('password', '')),
                dbname=self.config.get('dbname') or self.config.get('database', 'neondb'),
                port=self.config.get('port', 5432),
                sslmode=self.config.get('sslmode', 'require'),
                connect_timeout=10
            )
            return conexion
        except Exception as e:
            print(f"--> Error al conectar con PostgreSQL: {e}")
            return None

    @classmethod
    def _cerrar_conexion_lectura(cls):
        if cls._conexion_lectura is not None:
            try:
                cls._conexion_lectura.close()
            except Exception:
                pass
            cls._conexion_lectura = None

    def ejecutar_consulta(self, query, params=()):
        """Ejecuta una consulta de lectura reutilizando la conexión compartida."""
        with Database_connection._lock_lectura:
            for intento in range(2):
                conexion = Database_connection._conexion_lectura
                try:
                    if conexion is None or conexion.closed:
                        conexion = self.get_connection()
                        if conexion is None:
                            return None
                        Database_connection._conexion_lectura = conexion

                    # dict_row devuelve los resultados como diccionario
                    with conexion.cursor(row_factory=dict_row) as cursor:
                        cursor.execute(query, params)
                        resultados = cursor.fetchall()

                    # Cierra la transacción para que la siguiente lectura vea
                    # los cambios confirmados por las escrituras.
                    conexion.commit()
                    return resultados
                except Exception as e:
                    Database_connection._cerrar_conexion_lectura()
                    if intento == 0:
                        print(f"--> Conexión de lectura perdida, reintentando: {e}")
                        continue
                    print(f"--> Error al ejecutar consulta SQL: {e}")
                    return None
        return None

    @classmethod
    def cerrar_conexion_lectura(cls):
        """Cierra la conexión compartida; se invoca al terminar la app."""
        with cls._lock_lectura:
            cls._cerrar_conexion_lectura()


atexit.register(Database_connection.cerrar_conexion_lectura)