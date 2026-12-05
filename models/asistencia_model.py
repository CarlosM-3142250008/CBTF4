from models.database_connection import Database_connection


class AsistenciaModel:
    def __init__(self):
        self.db = Database_connection()

    @staticmethod
    def _normalizar_fecha(valor):
        if not valor:
            return None
        if hasattr(valor, "strftime"):
            return valor.strftime("%Y-%m-%d")
        texto = str(valor).strip()
        return texto[:10] if len(texto) >= 10 else None

    def obtener_convocatorias_vigentes(self):
        query = """
            SELECT
                c.id_convocatoria,
                c.tipo_sesion,
                a.nombre_academia,
                c.fecha_hora_inicio
            FROM "CBTF".convocatorias c
            JOIN "CBTF".academias a ON c.id_academia = a.id_academia
            WHERE DATE(c.fecha_hora_inicio) >= CURRENT_DATE
            ORDER BY c.fecha_hora_inicio ASC, c.id_convocatoria ASC;
        """
        return self.db.ejecutar_consulta(query) or []

    def existe_convocatoria_en_fecha(self, fecha, id_sesion=None):
        if not fecha:
            return False

        if id_sesion:
            query = """
                SELECT 1
                FROM "CBTF".convocatorias
                WHERE DATE(fecha_hora_inicio) = %s AND id_convocatoria = %s
                LIMIT 1;
            """
            if self.db.ejecutar_consulta(query, (fecha, id_sesion)):
                return True

        query_dia = """
            SELECT 1
            FROM "CBTF".convocatorias
            WHERE DATE(fecha_hora_inicio) = %s
            LIMIT 1;
        """
        return bool(self.db.ejecutar_consulta(query_dia, (fecha,)))

    def obtener_fechas_calendario(self, id_sesion=None):
        fechas_academia = set()
        fechas_asistencia = set()

        filas_conv = (
            self.db.ejecutar_consulta(
                """
                SELECT DISTINCT DATE(fecha_hora_inicio) AS fecha_conv
                FROM "CBTF".convocatorias;
                """
            )
            or []
        )
        for fila in filas_conv:
            val = fila.get("fecha_conv") if isinstance(fila, dict) else fila[0]
            fecha_norm = self._normalizar_fecha(val)
            if fecha_norm:
                fechas_academia.add(fecha_norm)

        if id_sesion:
            filas_asist = (
                self.db.ejecutar_consulta(
                    """
                    SELECT DISTINCT fecha
                    FROM "CBTF".asistencias
                    WHERE id_sesion = %s;
                    """,
                    (id_sesion,),
                )
                or []
            )
        else:
            filas_asist = (
                self.db.ejecutar_consulta(
                    """
                    SELECT DISTINCT fecha
                    FROM "CBTF".asistencias;
                    """
                )
                or []
            )

        for fila in filas_asist:
            val = fila.get("fecha") if isinstance(fila, dict) else fila[0]
            fecha_norm = self._normalizar_fecha(val)
            if fecha_norm:
                fechas_asistencia.add(fecha_norm)

        return {
            "academia": fechas_academia,
            "asistencia": fechas_asistencia,
            "todas": fechas_academia | fechas_asistencia,
        }

    def obtener_docentes(self):
        query = """
            SELECT id_usuario AS id, CONCAT(nombre, ' ', ape_pat) AS nombre
            FROM "CBTF".usuarios
            ORDER BY id_usuario ASC;
        """
        return self.db.ejecutar_consulta(query) or []

    def obtener_asistencias_dia(self, id_sesion, fecha, momento):
        if id_sesion:
            query = """
                SELECT id_usuario, estatus, minutos_retardo, motivo_justificacion
                FROM "CBTF".asistencias
                WHERE id_sesion = %s AND fecha = %s AND momento = %s
                ORDER BY id_asistencia ASC;
            """
            params = (id_sesion, fecha, momento)
        else:
            query = """
                SELECT id_usuario, estatus, minutos_retardo, motivo_justificacion
                FROM "CBTF".asistencias
                WHERE fecha = %s AND momento = %s
                ORDER BY id_asistencia ASC;
            """
            params = (fecha, momento)

        filas = self.db.ejecutar_consulta(query, params) or []
        mapa = {}
        for fila in filas:
            if isinstance(fila, dict):
                id_u = fila.get("id_usuario")
                mapa[id_u] = {
                    "estatus": fila.get("estatus") or "Presente",
                    "minutos_retardo": int(fila.get("minutos_retardo") or 0),
                    "motivo_justificacion": fila.get("motivo_justificacion") or "Sin motivo",
                }
            else:
                id_u = fila[0]
                mapa[id_u] = {
                    "estatus": fila[1] or "Presente",
                    "minutos_retardo": int(fila[2] or 0),
                    "motivo_justificacion": fila[3] or "Sin motivo",
                }
        return mapa

    def obtener_docentes_con_asistencia(self, id_sesion, fecha, momento):
        docentes = self.obtener_docentes()
        asistencias = self.obtener_asistencias_dia(id_sesion, fecha, momento)

        resultado = []
        for prof in docentes:
            prof_id = prof["id"]
            reg = asistencias.get(prof_id)
            estatus = reg["estatus"] if reg else "Presente"
            es_retardo = estatus == "Retardo"
            con_motivo = estatus in ("Retardo", "Justificado")
            minutos = reg["minutos_retardo"] if (reg and es_retardo) else 0
            motivo = reg["motivo_justificacion"] if (reg and con_motivo) else "Sin motivo"

            resultado.append(
                {
                    "id": prof_id,
                    "nombre": prof["nombre"],
                    "estatus": estatus,
                    "minutos_retardo": minutos,
                    "motivo_justificacion": motivo,
                    "tiene_registro": reg is not None,
                }
            )
        return resultado

    def obtener_reporte_asistencias(self, id_sesion=None, fecha=None):
        condiciones = []
        parametros = []

        if id_sesion:
            condiciones.append("a.id_sesion = %s")
            parametros.append(id_sesion)
        if fecha:
            condiciones.append("a.fecha = %s")
            parametros.append(fecha)

        where_sql = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""

        query = f"""
            SELECT
                a.fecha,
                ac.nombre_academia,
                c.tipo_sesion,
                a.momento,
                CONCAT(u.nombre, ' ', u.ape_pat, ' ', COALESCE(u.ape_mat, '')) AS docente,
                a.estatus,
                a.minutos_retardo,
                a.motivo_justificacion
            FROM "CBTF".asistencias a
            JOIN "CBTF".usuarios u ON a.id_usuario = u.id_usuario
            JOIN "CBTF".convocatorias c ON a.id_sesion = c.id_convocatoria
            JOIN "CBTF".academias ac ON c.id_academia = ac.id_academia
            {where_sql}
            ORDER BY a.fecha DESC, a.momento ASC, u.id_usuario ASC;
        """
        return self.db.ejecutar_consulta(query, tuple(parametros) if parametros else ()) or []

    def guardar_asistencias(self, registros, id_sesion, fecha, momento="Inicio de Sesión"):
        if not id_sesion or not registros:
            return 0

        conexion = self.db.get_connection()
        if not conexion:
            return 0

        guardados = 0
        try:
            with conexion.cursor() as cursor:
                cursor.execute(
                    'SELECT COALESCE(MAX(id_asistencia), 0) AS max_id FROM "CBTF".asistencias;'
                )
                res_max = cursor.fetchone()
                max_id = int(
                    res_max["max_id"] if isinstance(res_max, dict) else res_max[0]
                )

                for id_usuario, info in registros.items():
                    estado = info["estado"]
                    minutos = info["minutos"] if estado == "Retardo" else 0
                    motivo = (
                        info["motivo"]
                        if estado in ("Retardo", "Justificado")
                        else "Sin motivo"
                    )

                    cursor.execute(
                        """
                        SELECT id_asistencia
                        FROM "CBTF".asistencias
                        WHERE id_sesion = %s AND id_usuario = %s AND momento = %s;
                        """,
                        (id_sesion, id_usuario, momento),
                    )
                    existente = cursor.fetchone()

                    if existente:
                        id_asist = (
                            existente["id_asistencia"]
                            if isinstance(existente, dict)
                            else existente[0]
                        )
                        cursor.execute(
                            """
                            UPDATE "CBTF".asistencias
                            SET fecha = %s,
                                estatus = %s,
                                minutos_retardo = %s,
                                motivo_justificacion = %s
                            WHERE id_asistencia = %s;
                            """,
                            (fecha, estado, minutos, motivo, id_asist),
                        )
                    else:
                        max_id += 1
                        cursor.execute(
                            """
                            INSERT INTO "CBTF".asistencias (
                                id_asistencia, id_sesion, id_usuario, fecha,
                                estatus, momento, minutos_retardo, motivo_justificacion
                            )
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                            """,
                            (
                                max_id,
                                id_sesion,
                                id_usuario,
                                fecha,
                                estado,
                                momento,
                                minutos,
                                motivo,
                            ),
                        )
                    guardados += 1

            conexion.commit()
            return guardados
        except Exception as e:
            print(f"--> Error al guardar asistencias en BD: {e}")
            try:
                conexion.rollback()
            except Exception:
                pass
            return 0
        finally:
            conexion.close()