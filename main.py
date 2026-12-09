import sys


def _mostrar_error_configuracion():
    from tkinter import messagebox

    from models.rutas_app import es_frozen, ruta_config

    if es_frozen():
        mensaje = (
            "No se pudo preparar la configuración interna del ejecutable.\n\n"
            "Vuelve a copiar el archivo CBTF_GestionAcademias.exe completo o "
            "solicita una copia nueva."
        )
    else:
        mensaje = (
            "No se encontró una configuración válida de la base de datos.\n\n"
            f"Revisa el archivo:\n{ruta_config()}\n\n"
            "Puedes generarlo a partir de config.example.json o definir las "
            "variables CBTF_DB_HOST, CBTF_DB_NAME, CBTF_DB_USER y CBTF_DB_PASSWORD."
        )

    messagebox.showerror("Configuración faltante", mensaje)


def main():
    from models.bootstrap import provisionar_si_falta

    # En el .exe distribuible esto prepara config.json, las credenciales de
    # Google y el token en %LOCALAPPDATA%\CBTF sin intervención del usuario.
    provisionar_si_falta()

    if "--diagnostico" in sys.argv or "--diagnostic" in sys.argv:
        from models.diagnostico import ejecutar_diagnostico

        return ejecutar_diagnostico()

    from models.app_config import configuracion_db_completa
    from models.rutas_app import preparar_directorios

    preparar_directorios()
    if not configuracion_db_completa():
        _mostrar_error_configuracion()
        return 1

    from views.theme import aplicar_tema
    from views.icono_app import configurar_icono_proceso
    from views.login_view import LoginView
    from controllers.login_controller import LoginController

    configurar_icono_proceso()
    aplicar_tema()

    app_view = LoginView()
    LoginController(app_view)
    app_view.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
