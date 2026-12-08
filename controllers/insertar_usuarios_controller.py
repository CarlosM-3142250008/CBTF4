from tkinter import messagebox

from controllers.carga_asincrona import CargaAsincrona
from models.insertar_usuarios_model import UsuarioGestionModel
from views.dialogos import confirmar_eliminacion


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
        # Evita que un doble clic abra dos confirmaciones de borrado.
        self._eliminacion_en_curso = False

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

        # La contraseña solo viaja a la vista cuando la sesión es de
        # administrador; así el resto de roles no puede leerla desde la UI.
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

    def _validar_password(self, password, confirmacion, obligatoria):
        """Comprueba que la contraseña y su confirmación sean idénticas.

        En edición ambas pueden quedar vacías para conservar la contraseña
        actual; en el alta la contraseña es obligatoria.
        """
        if not password and not confirmacion:
            if not obligatoria:
                return True
            messagebox.showwarning(
                "Campos vacíos",
                "Por favor completa Nombre, Apellido Paterno, Usuario y Contraseña.",
            )
            return False

        if not password or not confirmacion:
            messagebox.showwarning(
                "Confirma la contraseña",
                "Escribe la contraseña en ambos campos para confirmarla.",
            )
            return False

        if password != confirmacion:
            messagebox.showerror(
                "Las contraseñas no coinciden",
                "La contraseña y su confirmación deben ser idénticas.",
            )
            return False

        return True

    def guardar_usuario(self):
        if self._usuario_editando is not None:
            self._actualizar_usuario_existente()
            return

        datos = self.view.obtener_datos_formulario()

        if not datos["nombre"] or not datos["ape_pat"] or not datos["usuario"]:
            messagebox.showwarning(
                "Campos vacíos",
                "Por favor completa Nombre, Apellido Paterno y Usuario.",
            )
            return

        if not self._validar_password(
            datos["password"],
            datos["password_confirmacion"],
            obligatoria=True,
        ):
            return

        if self.model.existe_nombre_usuario(datos["usuario"]):
            messagebox.showerror(
                "Usuario duplicado",
                f"El nombre de usuario '{datos['usuario']}' ya existe.",
            )
            return

        id_rol = self.roles_map.get(datos["rol"], 3)

        exito = self.model.registrar_usuario(
            nombre=datos["nombre"],
            ape_pat=datos["ape_pat"],
            ape_mat=datos["ape_mat"],
            usuario=datos["usuario"],
            pass_hash=datos["password"],
            id_rol=id_rol,
        )

        if exito:
            messagebox.showinfo("Éxito", f"¡Usuario '{datos['usuario']}' registrado correctamente!")
            self.view.limpiar_formulario()
            self.view.limpiar_busqueda_usuarios(enfocar=False)
            self.cargar_usuarios()
        else:
            messagebox.showerror("Error", "No se pudo registrar el usuario en la base de datos.")

    def _actualizar_usuario_existente(self):
        if not self.es_admin or not self._usuario_editando:
            return

        id_usuario = self._usuario_editando.get("id_usuario")
        datos = self.view.obtener_datos_formulario()

        if not datos["nombre"] or not datos["ape_pat"] or not datos["usuario"]:
            messagebox.showwarning(
                "Campos vacíos",
                "Por favor completa Nombre, Apellido Paterno y Usuario.",
            )
            return

        if not self._validar_password(
            datos["password"],
            datos["password_confirmacion"],
            obligatoria=False,
        ):
            return

        if self.model.existe_nombre_usuario(datos["usuario"], excluir_id_usuario=id_usuario):
            messagebox.showerror(
                "Usuario duplicado",
                f"El nombre de usuario '{datos['usuario']}' ya está en uso por otra cuenta.",
            )
            return

        id_rol = self.roles_map.get(datos["rol"], 3)
        nueva_password = datos["password"] or None

        exito = self.model.actualizar_usuario(
            id_usuario=id_usuario,
            nombre=datos["nombre"],
            ape_pat=datos["ape_pat"],
            ape_mat=datos["ape_mat"],
            usuario=datos["usuario"],
            id_rol=id_rol,
            pass_hash=nueva_password,
        )

        if exito:
            messagebox.showinfo(
                "Usuario actualizado",
                f"Los datos de '{datos['usuario']}' se actualizaron correctamente.",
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
        if self.id_usuario_actual is None:
            return False
        try:
            return int(id_usuario) == int(self.id_usuario_actual)
        except (TypeError, ValueError):
            return False

    def _alerta(self, tipo, titulo, mensaje):
        """Muestra un aviso modal sobre la ventana que contiene la vista."""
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
                if self._usuario_editando and int(self._usuario_editando.get("id_usuario", -1)) == int(id_usuario):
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
