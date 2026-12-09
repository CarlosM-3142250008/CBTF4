import atexit
import threading

import psycopg
from psycopg.rows import dict_row
from models.app_config import obtener_db_config


class Database_connection:
    """Acceso centralizado a PostgreSQL.

    Una sola conexión compartida y serializada con un lock atiende tanto las
    lecturas como las escrituras agrupadas. Así se evita pagar la creación de
    una conexión nueva en cada consulta o guardado.
    """

    _conexion_lectura = None
    _lock_lectura = threading.Lock()

    def __init__(self):
        self.config = obtener_db_config()

    def get_connection(self, autocommit=False):
        try:
            conexion = psycopg.connect(
                host=self.config.get('host', 'localhost'),
                user=self.config.get('user', 'postgres'),
                password=str(self.config.get('password', '')),
                dbname=self.config.get('dbname') or self.config.get('database', 'neondb'),
                port=self.config.get('port', 5432),
                sslmode=self.config.get('sslmode', 'require'),
                connect_timeout=10,
                autocommit=autocommit,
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

    @classmethod
    def _conexion_lectura_actual(cls, creador):
        """Devuelve la conexión compartida, creándola en modo autocommit.

        El autocommit evita el viaje extra de red que antes hacía cada
        ``commit`` de una lectura, sin cambiar los datos que se consultan:
        cada SELECT ve la última información confirmada.
        """
        conexion = cls._conexion_lectura
        if conexion is None or conexion.closed:
            conexion = creador.get_connection(autocommit=True)
            if conexion is not None:
                cls._conexion_lectura = conexion
        return conexion

    def ejecutar_consulta(self, query, params=()):
        """Ejecuta una consulta de lectura reutilizando la conexión compartida."""
        with Database_connection._lock_lectura:
            for intento in range(2):
                try:
                    conexion = Database_connection._conexion_lectura_actual(self)
                    if conexion is None:
                        return None

                    # dict_row devuelve los resultados como diccionario
                    with conexion.cursor(row_factory=dict_row) as cursor:
                        cursor.execute(query, params)
                        return cursor.fetchall()
                except Exception as e:
                    Database_connection._cerrar_conexion_lectura()
                    if intento == 0:
                        print(f"--> Conexión de lectura perdida, reintentando: {e}")
                        continue
                    print(f"--> Error al ejecutar consulta SQL: {e}")
                    return None
        return None

    def ejecutar_consultas(self, consultas):
        """Ejecuta varias lecturas estáticas en un solo viaje de red.

        Recibe una lista de consultas sin parámetros y devuelve una lista con
        un resultado por consulta, en el mismo orden. Al viajar juntas, tres
        pantallas que antes tardaban tres veces la latencia de la red ahora
        tardan una sola.
        """
        if not consultas:
            return []

        sql = ";\n".join(consulta.strip().rstrip(";") for consulta in consultas)
        with Database_connection._lock_lectura:
            for intento in range(2):
                try:
                    conexion = Database_connection._conexion_lectura_actual(self)
                    if conexion is None:
                        return None

                    with conexion.cursor(row_factory=dict_row) as cursor:
                        cursor.execute(sql)
                        resultados = []
                        while True:
                            resultados.append(cursor.fetchall())
                            if not cursor.nextset():
                                break
                        return resultados
                except Exception as e:
                    Database_connection._cerrar_conexion_lectura()
                    if intento == 0:
                        print(f"--> Conexión de lectura perdida, reintentando: {e}")
                        continue
                    print(f"--> Error al ejecutar consultas SQL: {e}")
                    return None
        return None

    def ejecutar_transaccion(self, operacion):
        """Ejecuta varias escrituras dentro de una sola transacción.

        ``operacion`` recibe un cursor con filas tipo diccionario y devuelve
        el resultado que se propaga al llamador. Se reutiliza la conexión
        compartida para no pagar la creación de una conexión nueva en cada
        guardado. El lock mantiene las lecturas en segundo plano fuera del
        estado intermedio de la transacción.
        """
        with Database_connection._lock_lectura:
            conexion = Database_connection._conexion_lectura_actual(self)
            if conexion is None:
                return None
            try:
                with conexion.transaction():
                    with conexion.cursor(row_factory=dict_row) as cursor:
                        return operacion(cursor)
            except (psycopg.OperationalError, psycopg.InterfaceError) as e:
                # La conexión quedó inutilizable: se descarta para que el
                # próximo acceso cree una limpia.
                Database_connection._cerrar_conexion_lectura()
                print(f"--> Conexión perdida durante la escritura: {e}")
                return None
            except Exception as e:
                # El context manager ya revirtió la transacción; la
                # conexión sigue siendo válida para las siguientes lecturas.
                print(f"--> Error al ejecutar la transacción SQL: {e}")
                return None

    @classmethod
    def cerrar_conexion_lectura(cls):
        """Cierra la conexión compartida; se invoca al terminar la app."""
        with cls._lock_lectura:
            cls._cerrar_conexion_lectura()


atexit.register(Database_connection.cerrar_conexion_lectura)