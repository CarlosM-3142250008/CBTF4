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

    def existe_asistencia_momento(self, id_sesion, fecha, momento):
        """Indica si un momento de la sesión ya fue guardado.

        La tabla de asistencias tiene una restricción única por sesión,
        docente y momento, así que la existencia de cualquier fila es
        suficiente para considerar que ese momento ya quedó registrado.
        """
        if not id_sesion or not fecha or not momento:
            return False

        filas = self.db.ejecutar_consulta(
            """
            SELECT 1 AS existe
            FROM "CBTF".asistencias
            WHERE id_sesion = %s AND fecha = %s AND momento = %s
            LIMIT 1;
            """,
            (id_sesion, fecha, momento),
        )
        return bool(filas)

    def obtener_reportes_subidos(self):
        """Devuelve el historial persistente de reportes subidos a Drive."""
        return self.db.ejecutar_consulta(
            """
            SELECT id_sesion, fecha, nombre_archivo, enlace_drive, subido_en
            FROM "CBTF".reportes_asistencia_drive
            ORDER BY subido_en DESC, id_reporte DESC;
            """
        ) or []

    def obtener_reporte_subido(self, id_sesion, fecha):
        """Busca el reporte persistido de una sesión y fecha concretas."""
        if not fecha:
            return None

        if id_sesion:
            filas = self.db.ejecutar_consulta(
                """
                SELECT id_sesion, fecha, nombre_archivo, enlace_drive, subido_en
                FROM "CBTF".reportes_asistencia_drive
                WHERE id_sesion = %s AND fecha = %s
                LIMIT 1;
                """,
                (id_sesion, fecha),
            )
        else:
            filas = self.db.ejecutar_consulta(
                """
                SELECT id_sesion, fecha, nombre_archivo, enlace_drive, subido_en
                FROM "CBTF".reportes_asistencia_drive
                WHERE id_sesion IS NULL AND fecha = %s
                LIMIT 1;
                """,
                (fecha,),
            )

        return filas[0] if filas else None

    def registrar_reporte_subido(
        self, id_sesion, fecha, nombre_archivo, enlace_drive
    ):
        """Registra un reporte subido sin crear filas duplicadas.

        Devuelve el registro que quedó guardado. Si otra instancia ya había
        registrado la misma sesión y fecha, devuelve el registro existente
        para que el controlador pueda descartar la copia recién subida.
        """
        if not fecha or not nombre_archivo or not enlace_drive:
            return None

        conexion = self.db.get_connection()
        if not conexion:
            return None

        try:
            with conexion.cursor() as cursor:
                if id_sesion:
                    cursor.execute(
                        """
                        INSERT INTO "CBTF".reportes_asistencia_drive
                            (id_sesion, fecha, nombre_archivo, enlace_drive)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (id_sesion, fecha) DO NOTHING
                        RETURNING id_sesion, fecha, nombre_archivo,
                                  enlace_drive, subido_en;
                        """,
                        (id_sesion, fecha, nombre_archivo, enlace_drive),
                    )
                    fila = cursor.fetchone()
                    if fila is None:
                        cursor.execute(
                            """
                            SELECT id_sesion, fecha, nombre_archivo,
                                   enlace_drive, subido_en
                            FROM "CBTF".reportes_asistencia_drive
                            WHERE id_sesion = %s AND fecha = %s
                            LIMIT 1;
                            """,
                            (id_sesion, fecha),
                        )
                        fila = cursor.fetchone()
                else:
                    # PostgreSQL permite varios NULL en una restricción
                    # única; se comprueba manualmente para no duplicar los
                    # reportes generales de una misma fecha.
                    cursor.execute(
                        """
                        SELECT id_sesion, fecha, nombre_archivo,
                               enlace_drive, subido_en
                        FROM "CBTF".reportes_asistencia_drive
                        WHERE id_sesion IS NULL AND fecha = %s
                        LIMIT 1
                        FOR UPDATE;
                        """,
                        (fecha,),
                    )
                    fila = cursor.fetchone()
                    if fila is None:
                        cursor.execute(
                            """
                            INSERT INTO "CBTF".reportes_asistencia_drive
                                (id_sesion, fecha, nombre_archivo, enlace_drive)
                            VALUES (NULL, %s, %s, %s)
                            RETURNING id_sesion, fecha, nombre_archivo,
                                      enlace_drive, subido_en;
                            """,
                            (fecha, nombre_archivo, enlace_drive),
                        )
                        fila = cursor.fetchone()

            conexion.commit()
        except Exception as e:
            print(f"--> Error al registrar el reporte en BD: {e}")
            try:
                conexion.rollback()
            except Exception:
                pass
            return None
        finally:
            conexion.close()

        if not fila:
            return None
        return {
            "id_sesion": fila[0],
            "fecha": fila[1],
            "nombre_archivo": fila[2],
            "enlace_drive": fila[3],
            "subido_en": fila[4],
        }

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