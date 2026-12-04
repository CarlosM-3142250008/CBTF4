from tkinter import messagebox
from models.insertar_usuarios_model import UsuarioGestionModel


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
        
        # Nueva bandera para evitar múltiples ventanas emergentes simultáneas
        self._eliminando_usuario = False

        self.roles_map = {
            "Jefe de Academia": 1,
            "Coordinador de Academia": 2,
            "Docente": 3,
        }

        self.view.puede_eliminar = self.es_admin
        self.view.puede_editar = self.es_admin
        self.view.id_usuario_actual = self.id_usuario_actual
        self.view.usuario_actual = self.usuario_actual
        self.view.on_eliminar_usuario = self.eliminar_usuario
        self.view.on_editar_usuario = self.iniciar_edicion_usuario
        self.view.on_cancelar_edicion = self.cancelar_edicion_usuario

        self.view.btn_guardar.configure(command=self.guardar_usuario)

    def cargar_usuarios(self):
        self._datos_cargados = False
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
        lista = self.model.obtener_todos_los_usuarios()
        self.view.mostrar_usuarios(lista)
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

        # Evita que un doble clic en "Editar" vuelva a precargar el mismo
        # usuario: si ya está en edición, solo se enfoca el formulario.
        id_usuario = usuario.get("id_usuario")
        if (
            self._usuario_editando
            and self._usuario_editando.get("id_usuario") == id_usuario
        ):
            self.view.enfocar_formulario()
            return

        self._usuario_editando = dict(usuario)
        self.view.cargar_datos_edicion(self._usuario_editando)

    def cancelar_edicion_usuario(self):
        self._usuario_editando = None
        self.view.salir_modo_edicion()

    def guardar_usuario(self):
        if self._usuario_editando is not None:
            self._actualizar_usuario_existente()
            return

        datos = self.view.obtener_datos_formulario()

        if not datos["nombre"] or not datos["ape_pat"] or not datos["usuario"] or not datos["password"]:
            messagebox.showwarning(
                "Campos vacíos",
                "Por favor completa Nombre, Apellido Paterno, Usuario y Contraseña.",
            )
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

    def eliminar_usuario(self, id_usuario):
        # Si ya se está procesando una eliminación, ignorar clics adicionales
        if self._eliminando_usuario:
            return

        if not self.es_admin:
            messagebox.showwarning(
                "Acceso restringido",
                "Solo el administrador puede eliminar usuarios.",
            )
            return

        if self._es_usuario_actual(id_usuario):
            messagebox.showwarning(
                "Acción no permitida",
                "No puedes eliminar tu propio usuario mientras tienes la sesión iniciada.",
            )
            return

        # Activamos la bandera antes de preguntar para bloquear clics rápidos
        self._eliminando_usuario = True

        if not messagebox.askyesno(
            "Eliminar usuario",
            "¿Deseas eliminar este usuario?\n\nEsta acción no se puede deshacer.",
        ):
            # Si el usuario dice que NO, liberamos la bandera para que pueda volver a intentar si quiere
            self._eliminando_usuario = False
            return

        if self.model.eliminar_usuario(id_usuario):
            messagebox.showinfo("Usuario eliminado", "El usuario se eliminó correctamente.")
            if self._usuario_editando and int(self._usuario_editando.get("id_usuario", -1)) == int(id_usuario):
                self._usuario_editando = None
                self.view.salir_modo_edicion()
            self.cargar_usuarios()
        else:
            messagebox.showerror(
                "Error",
                "No se pudo eliminar el usuario. Revisa la consola para ver el detalle.",
            )
        
        # Al terminar el proceso (éxito o error), liberamos la bandera
        self._eliminando_usuario = False
