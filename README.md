# ALAS — Sistema de Gestión de Academias

Aplicación de escritorio desarrollada para el Centro de Bachillerato Tecnológico Forestal No. 4 (CBTF No. 4) de Durango. Centraliza la gestión documental, las convocatorias y el pase de lista del Consejo Técnico Escolar y de las 14 academias del plantel, en sustitución de la coordinación que antes se hacía por WhatsApp y con archivos sueltos.

Está desarrollada en Python con CustomTkinter, utiliza una base de datos PostgreSQL alojada en Neon y se integra con la API de Google Drive v3. En pruebas con docentes del plantel redujo en 72.9 % el tiempo de las tareas administrativas y obtuvo una calificación de usabilidad de 82.5 sobre 100.

## Módulos

### Inicio de sesión
Validación de usuario y contraseña en un hilo en segundo plano, de modo que la pantalla no se congela mientras se consulta la base de datos. Muestra mensajes claros ante campos vacíos, datos incorrectos o fallas de conexión.

### Panel principal
Resumen en tiempo real con tres indicadores: próxima sesión programada, total de avisos y materiales, y porcentaje de puntualidad general. Incluye listas de las próximas academias convocadas y de los avisos recientes, con una etiqueta NUEVO en las publicaciones más recientes.

### Convocatorias
Programación de sesiones ordinarias y extraordinarias por academia, con calendario, hora en formato de 24 horas, documento oficial opcional y orden del día. Cuenta con pestañas de convocatorias programadas e historial, búsqueda por palabra clave, filtros por fecha, tipo y academia, y edición o eliminación con confirmación.

### Avisos y materiales
Dos columnas independientes. En la primera se publican comunicados institucionales dirigidos a todas las academias, solo a coordinadores o a una academia específica. En la segunda se comparten recursos académicos clasificados por currículum (Fundamental, Laboral o Ampliado) y por academia. Los archivos se suben a Google Drive, que organiza una subcarpeta por academia, y el enlace queda guardado en la base de datos para abrirlo con un clic.

### Control de asistencia
Pase de lista en tres momentos de la sesión: inicio, mitad y final. Cada docente puede marcarse como Presente, Ausente, Retardo (con minutos y motivo) o Justificado (con motivo oficial). Un calendario mensual marca los días con actividad y deja en modo de solo consulta las fechas pasadas para proteger el historial.

### Administración de usuarios
Alta, edición y eliminación de cuentas con nombre, apellidos, usuario, contraseña y rol. Cuenta con doble protección: la interfaz impide que el administrador elimine su propia sesión activa, y un trigger en PostgreSQL bloquea eliminar o cambiar el rol del último Jefe de Academia registrado.

## Roles y permisos

El menú lateral y los botones se adaptan automáticamente según el rol con el que se inicia sesión.

### Jefe de Academia (administrador)
- Acceso a todos los módulos.
- Crea, edita y elimina convocatorias.
- Publica avisos y materiales, y sube archivos locales a Google Drive.
- Pasa lista en las sesiones.
- Crea, edita y elimina cuentas de usuario.

### Coordinador de Academia
- Consulta el panel principal.
- Crea, edita y elimina convocatorias.
- Publica avisos y registra enlaces de materiales.
- Consulta el directorio de usuarios.

### Docente
- Consulta el panel principal y las convocatorias.
- Consulta avisos y abre los materiales compartidos de su academia.

## Arquitectura

El sistema sigue el patrón Modelo-Vista-Controlador, organizado en 35 módulos de Python: vistas en CustomTkinter, controladores con hilos asíncronos y validaciones, y modelos independientes para las consultas SQL.

La base de datos usa conexión cifrada con SSL, consultas parametrizadas y 10 tablas normalizadas en tercera forma normal bajo el esquema `CBTF`: `roles`, `usuarios`, `catalogo`, `academias`, `convocatorias`, `sesiones`, `asistencias`, `avisos`, `materiales` y `reportes_asistencia_drive`.

```
CBTF4/
├── assets/                  # Imágenes y recursos gráficos
├── controllers/             # Controladores
├── models/                  # Modelos y consultas SQL
├── views/                   # Vistas en CustomTkinter
├── scripts/                 # Scripts auxiliares
├── packaging/               # Archivos de empaquetado
├── portafolio/              # Material de portafolio
├── main.py                  # Punto de entrada
├── config.example.json      # Plantilla de configuración
├── alas_cbtf4_backup.sql    # Respaldo de la base de datos
├── construir_exe.ps1        # Script para generar el ejecutable
├── requirements.txt         # Dependencias de ejecución
└── requirements-build.txt   # Dependencias de construcción
```

## Requisitos

- Windows 10 u 11 (64 bits)
- Python 3
- Conexión a internet
- Una base de datos PostgreSQL (alojada en Neon)
- Credenciales de la API de Google Drive v3 y una carpeta de Drive para los materiales
- Cliente de PostgreSQL (`psql`) para restaurar la base de datos

Requisitos mínimos del equipo: procesador Intel Core i3 (8.ª generación) o AMD Ryzen 3 equivalente a 2.0 GHz, 4 GB de RAM (se recomiendan 8 GB), 150 MB de espacio en disco y resolución de pantalla de 1280 × 720 o superior.

## Instalación

1. Clonar el repositorio:

   ```bash
   git clone https://github.com/CarlosM-3142250008/CBTF4.git
   cd CBTF4
   ```

2. Crear y activar un entorno virtual:

   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. Instalar las dependencias:

   ```bash
   pip install -r requirements.txt
   ```

## Configuración

1. Crear el archivo de configuración a partir de la plantilla:

   ```bash
   copy config.example.json config.json
   ```

2. Editar `config.json` con los datos de conexión a la base de datos PostgreSQL y las credenciales de Google Drive. Este archivo contiene datos privados y no se incluye en el repositorio.

3. Restaurar la base de datos con el respaldo incluido:

   ```bash
   psql "CADENA_DE_CONEXION" -f alas_cbtf4_backup.sql
   ```

   La cadena de conexión se obtiene desde el panel de Neon y tiene el formato `postgresql://usuario:contraseña@host/base?sslmode=require`.

## Ejecución

```bash
python main.py
```

Al abrir la aplicación aparece la pantalla de inicio de sesión. El acceso se realiza con el usuario y la contraseña asignados por el Jefe de Academia.

## Generación del ejecutable

Para empaquetar la aplicación como un ejecutable de Windows:

```powershell
pip install -r requirements-build.txt
.\construir_exe.ps1
```

## Instalación del ejecutable (usuarios finales)

1. Descargar el archivo `alas.exe` proporcionado por la administración escolar.
2. Ejecutarlo. Si Windows muestra el aviso "Windows protegió su PC", seleccionar **Más información** y después **Ejecutar de todas formas**.

Para actualizar a una nueva versión se cierra la aplicación y se ejecuta el nuevo instalador en la misma carpeta. Los datos almacenados en la nube se conservan.

## Alcance

ALAS se enfoca en la coordinación administrativa y académica de las academias y del Consejo Técnico Escolar. No gestiona calificaciones, inscripciones ni expedientes de alumnos, nómina o contabilidad, ni correo electrónico institucional.

## Autores

- [@lowckeyy](https://github.com/lowckeyy)
- [@Dulce3077](https://github.com/Dulce3077)
- [@jadriansolu-alt](https://github.com/jadriansolu-alt)
- [@CarlosM-3142250008](https://github.com/CarlosM-3142250008)
- [@arantzagutierrezdominguez-max](https://github.com/arantzagutierrezdominguez-max)

Proyecto desarrollado en la Universidad Tecnológica de Durango, carrera de Tecnologías de la Información.
