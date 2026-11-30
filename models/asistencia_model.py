from models.database_connection import Database_connection


class AsistenciaModel:
    def __init__(self):
        self.db = Database_connection()

    def obtener_docentes(self):
        query = """
            SELECT id_usuario AS id, CONCAT(nombre, ' ', ape_pat) AS nombre
            FROM "CBTF".usuarios
            ORDER BY id_usuario ASC;
        """
        return self.db.ejecutar_consulta(query) or []

    def obtener_fechas_reuniones(self, id_sesion):
        """Devuelve un conjunto con las fechas (YYYY-MM-DD) donde hubo reunión/asistencia en la sesión."""
        query = """
            SELECT DISTINCT fecha
            FROM "CBTF".asistencias
            WHERE id_sesion = %s
            ORDER BY fecha ASC;
        """
        filas = self.db.ejecutar_consulta(query, (id_sesion,)) or []
        fechas = set()
        for fila in filas:
            val = fila.get("fecha") if isinstance(fila, dict) else fila[0]
            if val is not None:
                texto = val.strftime("%Y-%m-%d") if hasattr(val, "strftime") else str(val)[:10]
                if texto:
                    fechas.add(texto)
        return fechas

    def obtener_asistencias_dia(self, id_sesion, fecha, momento):
        """Obtiene los registros guardados para una sesión, fecha y momento."""
        query = """
            SELECT id_usuario, estatus, minutos_retardo, motivo_justificacion
            FROM "CBTF".asistencias
            WHERE id_sesion = %s AND fecha = %s AND momento = %s;
        """
        filas = self.db.ejecutar_consulta(query, (id_sesion, fecha, momento)) or []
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
        """Combina la lista de docentes con su registro en la fecha y momento indicados."""
        docentes = self.obtener_docentes()
        asistencias = self.obtener_asistencias_dia(id_sesion, fecha, momento)

        resultado = []
        for prof in docentes:
            prof_id = prof["id"]
            reg = asistencias.get(prof_id)
            estatus = reg["estatus"] if reg else "Presente"
            minutos = reg["minutos_retardo"] if (reg and estatus == "Retardo") else 0
            motivo = (
                reg["motivo_justificacion"]
                if (reg and estatus == "Retardo")
                else "Sin motivo"
            )

            resultado.append({
                "id": prof_id,
                "nombre": prof["nombre"],
                "estatus": estatus,
                "minutos_retardo": minutos,
                "motivo_justificacion": motivo,
                "tiene_registro": reg is not None,
            })
        return resultado

    def guardar_asistencia(
        self,
        id_sesion,
        id_usuario,
        fecha,
        estatus,
        momento="Inicio de Sesión",
        minutos_retardo=0,
        motivo_justificacion="Sin motivo",
        conexion=None,
    ):
        conexion_propia = conexion is None
        if conexion_propia:
            conexion = self.db.get_connection()
            if not conexion:
                return False

        try:
            with conexion.cursor() as cursor:
                query_check = """
                    SELECT id_asistencia
                    FROM "CBTF".asistencias
                    WHERE id_sesion = %s AND id_usuario = %s AND momento = %s AND fecha = %s;
                """
                cursor.execute(query_check, (id_sesion, id_usuario, momento, fecha))
                resultado = cursor.fetchone()

                if resultado:
                    id_asist = (
                        resultado["id_asistencia"]
                        if isinstance(resultado, dict)
                        else resultado[0]
                    )
                    query_update = """
                        UPDATE "CBTF".asistencias
                        SET estatus = %s,
                            minutos_retardo = %s,
                            motivo_justificacion = %s
                        WHERE id_asistencia = %s;
                    """
                    cursor.execute(
                        query_update,
                        (estatus, minutos_retardo, motivo_justificacion, id_asist),
                    )
                else:
                    query_max_id = (
                        'SELECT COALESCE(MAX(id_asistencia), 0) + 1 AS next_id FROM "CBTF".asistencias;'
                    )
                    cursor.execute(query_max_id)
                    res_max = cursor.fetchone()
                    next_id = (
                        res_max["next_id"] if isinstance(res_max, dict) else res_max[0]
                    )

                    query_insert = """
                        INSERT INTO "CBTF".asistencias (
                            id_asistencia, id_sesion, id_usuario, fecha,
                            estatus, momento, minutos_retardo, motivo_justificacion
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s);
                    """
                    cursor.execute(
                        query_insert,
                        (
                            next_id,
                            id_sesion,
                            id_usuario,
                            fecha,
                            estatus,
                            momento,
                            minutos_retardo,
                            motivo_justificacion,
                        ),
                    )

                conexion.commit()
                return True
        except Exception as e:
            print(f"--> Error al guardar asistencia en BD: {e}")
            if conexion:
                try:
                    conexion.rollback()
                except Exception:
                    pass
            return False
        finally:
            if conexion_propia and conexion:
                conexion.close()

    def guardar_asistencias(self, registros, id_sesion, fecha, momento="Inicio de Sesión"):
        conexion = self.db.get_connection()
        if not conexion:
            return 0

        guardados = 0
        try:
            for id_usuario, info in registros.items():
                estado = info["estado"]
                minutos = info["minutos"] if estado == "Retardo" else 0
                motivo = info["motivo"] if estado == "Retardo" else "Sin motivo"

                if self.guardar_asistencia(
                    id_sesion=id_sesion,
                    id_usuario=id_usuario,
                    fecha=fecha,
                    estatus=estado,
                    momento=momento,
                    minutos_retardo=minutos,
                    motivo_justificacion=motivo,
                    conexion=conexion,
                ):
                    guardados += 1
            return guardados
        finally:
            conexion.close()