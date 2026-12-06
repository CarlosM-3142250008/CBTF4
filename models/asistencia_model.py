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

        # La consulta original comprobaba primero la sesión concreta y, si no
        # existía, cualquier convocatoria del día. El resultado final es el
        # mismo que preguntar una sola vez por el día, sin el viaje extra.
        query = """
            SELECT 1
            FROM "CBTF".convocatorias
            WHERE DATE(fecha_hora_inicio) = %s
            LIMIT 1;
        """
        return bool(self.db.ejecutar_consulta(query, (fecha,)))

    def obtener_fechas_calendario(self, id_sesion=None):
        fechas_academia = set()
        fechas_asistencia = set()

        if id_sesion:
            query = """
                SELECT 'academia' AS origen, DATE(fecha_hora_inicio) AS fecha
                FROM "CBTF".convocatorias
                UNION
                SELECT 'asistencia' AS origen, fecha
                FROM "CBTF".asistencias
                WHERE id_sesion = %s;
            """
            filas = self.db.ejecutar_consulta(query, (id_sesion,)) or []
        else:
            query = """
                SELECT 'academia' AS origen, DATE(fecha_hora_inicio) AS fecha
                FROM "CBTF".convocatorias
                UNION
                SELECT 'asistencia' AS origen, fecha
                FROM "CBTF".asistencias;
            """
            filas = self.db.ejecutar_consulta(query) or []

        for fila in filas:
            val = fila.get("fecha") if isinstance(fila, dict) else fila[1]
            fecha_norm = self._normalizar_fecha(val)
            if not fecha_norm:
                continue
            origen = fila.get("origen") if isinstance(fila, dict) else fila[0]
            if origen == "academia":
                fechas_academia.add(fecha_norm)
            else:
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
        if id_sesion:
            filtro_sesion = "AND a.id_sesion = %s"
            params = (fecha, momento, id_sesion)
        else:
            filtro_sesion = ""
            params = (fecha, momento)

        # Un solo viaje: se traen los docentes y, por cada uno, su último
        # registro del momento. El LATERAL reproduce el comportamiento del
        # mapa anterior (la fila de id_asistencia más alta prevalece).
        query = f"""
            SELECT u.id_usuario AS id,
                   CONCAT(u.nombre, ' ', u.ape_pat) AS nombre,
                   ult.estatus, ult.minutos_retardo, ult.motivo_justificacion
            FROM "CBTF".usuarios u
            LEFT JOIN LATERAL (
                SELECT a.estatus, a.minutos_retardo, a.motivo_justificacion
                FROM "CBTF".asistencias a
                WHERE a.id_usuario = u.id_usuario
                  AND a.fecha = %s
                  AND a.momento = %s
                  {filtro_sesion}
                ORDER BY a.id_asistencia DESC
                LIMIT 1
            ) ult ON TRUE
            ORDER BY u.id_usuario ASC;
        """

        resultado = []
        for fila in self.db.ejecutar_consulta(query, params) or []:
            tiene_registro = fila.get("estatus") is not None
            estatus = fila.get("estatus") or "Presente"
            es_retardo = estatus == "Retardo"
            con_motivo = estatus in ("Retardo", "Justificado")
            minutos = (
                int(fila.get("minutos_retardo") or 0)
                if (tiene_registro and es_retardo)
                else 0
            )
            motivo = (
                fila.get("motivo_justificacion") or "Sin motivo"
                if (tiene_registro and con_motivo)
                else "Sin motivo"
            )

            resultado.append(
                {
                    "id": fila.get("id"),
                    "nombre": fila.get("nombre"),
                    "estatus": estatus,
                    "minutos_retardo": minutos,
                    "motivo_justificacion": motivo,
                    "tiene_registro": tiene_registro,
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

        def operacion(cursor):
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
            return fila

        fila = self.db.ejecutar_transaccion(operacion)
        if not fila:
            return None
        return {
            "id_sesion": fila["id_sesion"],
            "fecha": fila["fecha"],
            "nombre_archivo": fila["nombre_archivo"],
            "enlace_drive": fila["enlace_drive"],
            "subido_en": fila["subido_en"],
        }

    def guardar_asistencias(self, registros, id_sesion, fecha, momento="Inicio de Sesión"):
        if not id_sesion or not registros:
            return 0

        ids = [int(id_usuario) for id_usuario in registros]

        def operacion(cursor):
            # Una sola consulta trae el máximo id y los registros que ya
            # existen para este momento de la sesión.
            cursor.execute(
                """
                WITH limites AS (
                    SELECT COALESCE(MAX(id_asistencia), 0) AS max_id
                    FROM "CBTF".asistencias
                )
                SELECT l.max_id, a.id_usuario, a.id_asistencia
                FROM limites l
                LEFT JOIN "CBTF".asistencias a
                    ON a.id_sesion = %s
                   AND a.momento = %s
                   AND a.id_usuario = ANY(%s)
                ORDER BY a.id_asistencia;
                """,
                (id_sesion, momento, ids),
            )
            filas = cursor.fetchall()
            max_id = int(filas[0]["max_id"] or 0) if filas else 0
            existentes = {}
            for fila in filas:
                if fila["id_usuario"] is not None:
                    existentes.setdefault(
                        fila["id_usuario"], fila["id_asistencia"]
                    )

            actualizaciones = []
            nuevos = []
            for id_usuario, info in registros.items():
                estado = info["estado"]
                minutos = info["minutos"] if estado == "Retardo" else 0
                motivo = (
                    info["motivo"]
                    if estado in ("Retardo", "Justificado")
                    else "Sin motivo"
                )

                if id_usuario in existentes:
                    actualizaciones.append(
                        (
                            existentes[id_usuario],
                            fecha,
                            estado,
                            minutos,
                            motivo,
                        )
                    )
                else:
                    max_id += 1
                    nuevos.append(
                        (
                            max_id,
                            id_sesion,
                            id_usuario,
                            fecha,
                            estado,
                            momento,
                            minutos,
                            motivo,
                        )
                    )

            if actualizaciones:
                valores = ", ".join(
                    ["(%s, %s, %s, %s, %s)"] * len(actualizaciones)
                )
                params = [valor for fila in actualizaciones for valor in fila]
                cursor.execute(
                    f"""
                    UPDATE "CBTF".asistencias AS a
                    SET fecha = v.fecha::date,
                        estatus = v.estatus,
                        minutos_retardo = v.minutos::int,
                        motivo_justificacion = v.motivo
                    FROM (VALUES {valores}) AS v(
                        id_asistencia, fecha, estatus, minutos, motivo
                    )
                    WHERE a.id_asistencia = v.id_asistencia;
                    """,
                    params,
                )

            if nuevos:
                valores = ", ".join(
                    ["(%s, %s, %s, %s, %s, %s, %s, %s)"] * len(nuevos)
                )
                params = [valor for fila in nuevos for valor in fila]
                cursor.execute(
                    f"""
                    INSERT INTO "CBTF".asistencias (
                        id_asistencia, id_sesion, id_usuario, fecha,
                        estatus, momento, minutos_retardo, motivo_justificacion
                    )
                    SELECT v.id_asistencia, v.id_sesion, v.id_usuario,
                           v.fecha::date, v.estatus, v.momento,
                           v.minutos::int, v.motivo
                    FROM (VALUES {valores}) AS v(
                        id_asistencia, id_sesion, id_usuario, fecha,
                        estatus, momento, minutos, motivo
                    );
                    """,
                    params,
                )

            return len(registros)

        resultado = self.db.ejecutar_transaccion(operacion)
        return int(resultado) if resultado else 0