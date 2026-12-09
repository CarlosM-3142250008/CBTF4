import re
import unicodedata
from tkinter import messagebox

from controllers.carga_asincrona import CargaAsincrona
from models.insertar_usuarios_model import UsuarioGestionModel
from views.dialogos import confirmar_eliminacion

RE_NOMBRE_PERSONA = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+(?:[ '\-][A-Za-zÁÉÍÓÚÜÑáéíóúüñ]+)*$")
RE_USUARIO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,29}$")


class UsuariosController:
    def __init__(self, view, es_admin=False, id_usuario_actual=None, usuario_actual=None):
        self.view = view
        self.model = UsuarioGestionModel()
        self.es_admin = bool(es_admin)
        self.id_usuario_actual = id_usuario_actual
        self.usuario_actual = usuario_actual
        self._carga_after_id = None
        self._datos_cargados = False
        self._usuario_editando = None
        self._carga_async = CargaAsincrona(self.view)
        self._eliminacion_en_curso = False
        self._guardando = False

        self.roles_map = {
            "Jefe de Academia": 1,
            "Coordinador de Academia": 2,
            "Docente": 3,
        }

        self.view.puede_eliminar = self.es_admin
        self.view.puede_editar = self.es_admin
        self.view.puede_ver_password = self.es_admin
        self.view.id_usuario_actual = self.id_usuario_actual
        self.view.usuario_actual = self.usuario_actual
        self.view.on_eliminar_usuario = self.eliminar_usuario
        self.view.on_editar_usuario = self.iniciar_edicion_usuario
        self.view.on_cancelar_edicion = self.cancelar_edicion_usuario

        self.view.btn_guardar.configure(command=self.guardar_usuario)

    def cargar_usuarios(self):
        self._datos_cargados = False
        self._carga_async.cancelar()
        if self._carga_after_id is not None:
            try:
                self.view.after_cancel(self._carga_after_id)
            except Exception:
                pass
        self.view.mostrar_cargando()
        self._carga_after_id = self.view.after(40, self._cargar_usuarios_ahora)

    def _cargar_usuarios_ahora(self):
        self._carga_after_id = None
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        self._carga_async.ejecutar(
            self.model.obtener_todos_los_usuarios,
            self._aplicar_usuarios,
        )

    def _aplicar_usuarios(self, ok, datos):
        try:
            if not self.view.winfo_exists():
                return
        except Exception:
            return

        if not ok:
            print(f"--> No se pudieron cargar los usuarios: {datos}")
            datos = []

        if datos and not self.es_admin:
            datos = [
                {
                    clave: valor
                    for clave, valor in usuario.items()
                    if clave != "pass_hash"
                }
                for usuario in datos
            ]

        self.view.mostrar_usuarios(datos)
        self._datos_cargados = True

    def iniciar_edicion_usuario(self, usuario):
        if not self.es_admin:
            messagebox.showwarning(
                "Acceso restringido",
                "Solo el Jefe de Academia puede editar usuarios.",
            )
            return
        if not usuario:
            return
        self._usuario_editando = dict(usuario)
        self.view.cargar_datos_edicion(self._usuario_editando)

    def cancelar_edicion_usuario(self):
        self._usuario_editando = None
        self.view.salir_modo_edicion()

    @staticmethod
    def _normalizar_espacios(texto):
        return " ".join(str(texto or "").split())

    @staticmethod
    def _sin_acentos_minusculas(texto):
        base = unicodedata.normalize("NFKD", str(texto or ""))
        return "".join(c for c in base if not unicodedata.combining(c)).strip().casefold()

    def _validar_nombre_campo(self, valor, etiqueta_campo, obligatorio=True, min_len=2, max_len=60):
        limpio = self._normalizar_espacios(valor)
        if not limpio:
            if obligatorio:
                return False, f"El campo '{etiqueta_campo}' es obligatorio."
            return True, ""

        if len(limpio) < min_len:
            return False, f"'{etiqueta_campo}' debe tener al menos {min_len} caracteres."

        if len(limpio) > max_len:
            return False, f"'{etiqueta_campo}' no puede exceder {max_len} caracteres."

        if not RE_NOMBRE_PERSONA.match(limpio):
            return (
                False,
                f"'{etiqueta_campo}' solo puede contener letras, espacios, apóstrofes o guiones.",
            )

        return True, limpio

    def _validar_usuario(self, usuario_raw):
        usuario = str(usuario_raw or "").strip()
        if not usuario:
            return False, "El campo 'Usuario' es obligatorio."

        if any(ch.isspace() for ch in usuario):
            return False, "El nombre de usuario no puede contener espacios."

        if len(usuario) < 3:
            return False, "El nombre de usuario debe tener al menos 3 caracteres."

        if len(usuario) > 30:
            return False, "El nombre de usuario no puede exceder 30 caracteres."

        if not RE_USUARIO.match(usuario):
            return (
                False,
                "El usuario debe iniciar con letra o número y solo puede usar letras, números, punto (.), guion (-) o guion bajo (_).",
            )

        return True, usuario

    def _validar_rol(self, rol):
        rol_limpio = str(rol or "").strip()
        if not rol_limpio or rol_limpio not in self.roles_map:
            return False, "Selecciona un rol válido para el usuario."
        return True, rol_limpio

    def _validar_password(self, password_raw, confirmacion_raw, obligatoria, password_actual=None):
        password = str(password_raw or "")
        confirmacion = str(confirmacion_raw or "")

        if not password and not confirmacion:
            if not obligatoria:
                return True, None
            return False, "Por favor ingresa y confirma la contraseña."

        if not password or not confirmacion:
            return False, "Escribe la contraseña en ambos campos para confirmarla."

        if password != confirmacion:
            return False, "La contraseña y su confirmación deben ser idénticas."

        if not password.strip() or password != password.strip():
            return False, "La contraseña no puede estar vacía ni empezar o terminar con espacios."

        if len(password) < 6:
            return False, "La contraseña debe tener al menos 6 caracteres."

        if len(password) > 128:
            return False, "La contraseña no puede exceder 128 caracteres."

        if not obligatoria and password_actual is not None and password == str(password_actual):
            return False, "La nueva contraseña debe ser diferente a la contraseña actual."

        return True, password

    def _validar_formulario_completo(self, datos, es_edicion=False, usuario_previo=None):
        if not isinstance(datos, dict):
            return False, "No se pudieron leer los datos del formulario."

        ok_nombre, res_nombre = self._validar_nombre_campo(
            datos.get("nombre"), "Nombre(s)", obligatorio=True, min_len=2, max_len=60
        )
        if not ok_nombre:
            return False, res_nombre

        ok_pat, res_pat = self._validar_nombre_campo(
            datos.get("ape_pat"), "Apellido Paterno", obligatorio=True, min_len=2, max_len=60
        )
        if not ok_pat:
            return False, res_pat

        ok_mat, res_mat = self._validar_nombre_campo(
            datos.get("ape_mat"), "Apellido Materno", obligatorio=False, min_len=2, max_len=60
        )
        if not ok_mat:
            return False, res_mat

        ok_usr, res_usr = self._validar_usuario(datos.get("usuario"))
        if not ok_usr:
            return False, res_usr

        ok_rol, res_rol = self._validar_rol(datos.get("rol"))
        if not ok_rol:
            return False, res_rol

        pass_actual = (usuario_previo or {}).get("pass_hash") if es_edicion else None
        ok_pwd, res_pwd = self._validar_password(
            datos.get("password"),
            datos.get("password_confirmacion"),
            obligatoria=not es_edicion,
            password_actual=pass_actual,
        )
        if not ok_pwd:
            return False, res_pwd

        return True, {
            "nombre": res_nombre,
            "ape_pat": res_pat,
            "ape_mat": res_mat,
            "usuario": res_usr,
            "rol": res_rol,
            "password": res_pwd,
        }

    def guardar_usuario(self):
        if self._guardando:
            return

        self._guardando = True
        try:
            self.view.btn_guardar.configure(state="disabled")
            if self._usuario_editando is not None:
                self._actualizar_usuario_existente()
            else:
                self._registrar_usuario_nuevo()
        finally:
            self._guardando = False
            try:
                if self.view.winfo_exists():
                    self.view.btn_guardar.configure(state="normal")
            except Exception:
                pass

    def _registrar_usuario_nuevo(self):
        datos = self.view.obtener_datos_formulario()
        valido, resultado = self._validar_formulario_completo(datos, es_edicion=False)
        if not valido:
            messagebox.showwarning("Validación de usuario", resultado)
            return

        try:
            duplicado = self.model.existe_nombre_usuario(resultado["usuario"])
        except Exception as e:
            print(f"--> Error al verificar usuario duplicado: {e}")
            messagebox.showerror(
                "Error de conexión",
                "No se pudo verificar si el nombre de usuario ya existe.",
            )
            return

        if duplicado:
            messagebox.showerror(
                "Usuario duplicado",
                f"El nombre de usuario '{resultado['usuario']}' ya existe.",
            )
            return

        id_rol = self.roles_map[resultado["rol"]]

        exito = self.model.registrar_usuario(
            nombre=resultado["nombre"],
            ape_pat=resultado["ape_pat"],
            ape_mat=resultado["ape_mat"],
            usuario=resultado["usuario"],
            pass_hash=resultado["password"],
            id_rol=id_rol,
        )

        if exito:
            messagebox.showinfo(
                "Éxito",
                f"¡Usuario '{resultado['usuario']}' registrado correctamente!",
            )
            self.view.limpiar_formulario()
            self.view.limpiar_busqueda_usuarios(enfocar=False)
            self.cargar_usuarios()
        else:
            messagebox.showerror(
                "Error",
                "No se pudo registrar el usuario en la base de datos.",
            )

    def _actualizar_usuario_existente(self):
        if not self.es_admin:
            messagebox.showwarning(
                "Acceso restringido",
                "Solo el Jefe de Academia puede modificar usuarios.",
            )
            return

        if not self._usuario_editando:
            return

        id_usuario = self._usuario_editando.get("id_usuario")
        if id_usuario is None:
            messagebox.showerror(
                "Error de edición",
                "No se identificó el usuario que deseas editar.",
            )
            return

        datos = self.view.obtener_datos_formulario()
        valido, resultado = self._validar_formulario_completo(
            datos,
            es_edicion=True,
            usuario_previo=self._usuario_editando,
        )
        if not valido:
            messagebox.showwarning("Validación de usuario", resultado)
            return

        try:
            duplicado = self.model.existe_nombre_usuario(
                resultado["usuario"], excluir_id_usuario=id_usuario
            )
        except Exception as e:
            print(f"--> Error al verificar usuario duplicado en edición: {e}")
            messagebox.showerror(
                "Error de conexión",
                "No se pudo verificar si el nombre de usuario está disponible.",
            )
            return

        if duplicado:
            messagebox.showerror(
                "Usuario duplicado",
                f"El nombre de usuario '{resultado['usuario']}' ya está en uso por otra cuenta.",
            )
            return

        id_rol = self.roles_map[resultado["rol"]]

        exito = self.model.actualizar_usuario(
            id_usuario=id_usuario,
            nombre=resultado["nombre"],
            ape_pat=resultado["ape_pat"],
            ape_mat=resultado["ape_mat"],
            usuario=resultado["usuario"],
            id_rol=id_rol,
            pass_hash=resultado["password"],
        )

        if exito:
            messagebox.showinfo(
                "Usuario actualizado",
                f"Los datos de '{resultado['usuario']}' se actualizaron correctamente.",
            )
            self._usuario_editando = None
            self.view.salir_modo_edicion()
            self.view.limpiar_busqueda_usuarios(enfocar=False)
            self.cargar_usuarios()
        else:
            messagebox.showerror(
                "Error",
                "No se pudieron guardar los cambios del usuario.",
            )

    def _es_usuario_actual(self, id_usuario):
        if self.id_usuario_actual is not None:
            try:
                if int(id_usuario) == int(self.id_usuario_actual):
                    return True
            except (TypeError, ValueError):
                pass

        if self.usuario_actual:
            for u in getattr(self.view, "_usuarios", []) or []:
                try:
                    if int(u.get("id_usuario")) == int(id_usuario):
                        if self._sin_acentos_minusculas(
                            u.get("usuario")
                        ) == self._sin_acentos_minusculas(self.usuario_actual):
                            return True
                except (TypeError, ValueError):
                    continue
        return False

    def _alerta(self, tipo, titulo, mensaje):
        try:
            parent = self.view.winfo_toplevel()
        except Exception:
            parent = None
        if parent is None:
            return tipo(titulo, mensaje)
        return tipo(titulo, mensaje, parent=parent)

    def eliminar_usuario(self, id_usuario):
        if self._eliminacion_en_curso:
            return
        self._eliminacion_en_curso = True
        try:
            if not self.es_admin:
                self._alerta(
                    messagebox.showwarning,
                    "Acceso restringido",
                    "Solo el administrador puede eliminar usuarios.",
                )
                return

            if id_usuario is None:
                self._alerta(
                    messagebox.showwarning,
                    "Usuario no válido",
                    "No se pudo identificar el usuario a eliminar.",
                )
                return

            if self._es_usuario_actual(id_usuario):
                self._alerta(
                    messagebox.showwarning,
                    "Acción no permitida",
                    "No puedes eliminar tu propio usuario mientras tienes la sesión iniciada.",
                )
                return

            if not confirmar_eliminacion(
                self.view,
                "Eliminar usuario",
                "¿Deseas eliminar este usuario?\n\nEsta acción no se puede deshacer.",
            ):
                return

            if self.model.eliminar_usuario(id_usuario):
                self._alerta(
                    messagebox.showinfo,
                    "Usuario eliminado",
                    "El usuario se eliminó correctamente.",
                )
                if (
                    self._usuario_editando
                    and int(self._usuario_editando.get("id_usuario", -1)) == int(id_usuario)
                ):
                    self._usuario_editando = None
                    self.view.salir_modo_edicion()
                self.cargar_usuarios()
            else:
                self._alerta(
                    messagebox.showerror,
                    "Error",
                    "No se pudo eliminar el usuario. Revisa la consola para ver el detalle.",
                )
        finally:
            self._eliminacion_en_curso = False