This file is a merged representation of a subset of the codebase, containing files not matching ignore patterns, combined into a single document by Repomix.

# File Summary

## Purpose
This file contains a packed representation of a subset of the repository's contents that is considered the most important context.
It is designed to be easily consumable by AI systems for analysis, code review,
or other automated processes.

## File Format
The content is organized as follows:
1. This summary section
2. Repository information
3. Directory structure
4. Repository files (if enabled)
5. Multiple file entries, each consisting of:
  a. A header with the file path (## File: path/to/file)
  b. The full contents of the file in a code block

## Usage Guidelines
- This file should be treated as read-only. Any changes should be made to the
  original repository files, not this packed version.
- When processing this file, use the file path to distinguish
  between different files in the repository.
- Be aware that this file may contain sensitive information. Handle it with
  the same level of security as you would the original repository.

## Notes
- Some files may have been excluded based on .gitignore rules and Repomix's configuration
- Binary files are not included in this packed representation. Please refer to the Repository Structure section for a complete list of file paths, including binary files
- Files matching these patterns are excluded: **/.*, BD/*.sql, node_modules, dist, build, *.lock
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
````
LMS-main/
  routes/
    __init__.py
    admin.py
    alumno.py
    auth.py
    decorators.py
    profesor.py
  static/
    css/
      admin/
        admin-layout.css
        asignar_alumnos.css
        asignar_profesor.css
        clases.css
        dashboard.css
        formulario_clase.css
        formulario_materia.css
        formulario_usuario.css
        materias.css
        usuarios.css
      bienvenida.css
    js/
      admin/
        admin-layout.js
        asignar_alumnos.js
        asignar_profesor.js
        clases.js
        dashboard.js
        formulario_clase.js
        formulario_materia.js
        formulario_usuario.js
        materias.js
        usuarios.js
      bienvenida.js
      materiales.js
    separador.txt
  templates/
    admin/
      asignar_alumnos.html
      asignar_profesor.html
      carreras.html
      clases.html
      dashboard.html
      formulario_carrera.html
      formulario_clase.html
      formulario_materia.html
      formulario_periodo.html
      formulario_usuario.html
      materiales_unidad.html
      materias.html
      periodos.html
      unidades_clase.html
      usuarios.html
    alumno/
      clases.html
      dashboard.html
      detalle_clase.html
      material.html
    auth/
      login.html
    errors/
      403.html
      404.html
      500.html
    profesor/
      clases.html
      compartir_material.html
      creacion.html
      dashboard.html
      detalle_clase.html
      detalle_material.html
      detalle_unidad.html
      editar_material.html
      formulario_unidad.html
      materiales_compartidos.html
      materiales.html
    base.html
    Bienvenida.html
    separador.txt
  01_schema.sql
  02_seed_roles.sql
  03_init_admin.py
  04_seed_carreras.sql
  06_seed_material_demo.py
  app.py
  base_datos_lms_upq.sql
  config.py
  db_bootstrap.py
  desktop.ini
  docker-compose.yml
  Dockerfile
  extensions.py
  models.py
  README.md
  requirements.txt
  run_init.sh
````

# Files

## File: LMS-main/routes/__init__.py
````python
from flask import Blueprint, render_template


main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def bienvenida():
    return render_template("Bienvenida.html")


def register_blueprints(app):
    from routes.admin import admin_bp
    from routes.alumno import alumno_bp
    from routes.auth import auth_bp
    from routes.profesor import profesor_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(profesor_bp)
    app.register_blueprint(alumno_bp)
````

## File: LMS-main/routes/admin.py
````python
from flask import Blueprint, flash, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash
from datetime import date

from extensions import db
from models import (
    Alumno,
    Carrera,
    Clase,
    ClaseProfesor,
    Inscripcion,
    Materia,
    PeriodoAcademico,
    Profesor,
    Rol,
    Unidad,
    Usuario,
)
from routes.decorators import role_required


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def get_role(nombre):
    nombre = nombre.strip().upper()

    rol = Rol.query.filter_by(nombre=nombre).first()

    if rol is None:
        rol = Rol(
            nombre=nombre,
            descripcion=f"Rol {nombre}"
        )
        db.session.add(rol)
        db.session.flush()

    return rol


def form_bool(nombre):
    return request.form.get(nombre) in {"on", "true", "1", "si", "sí"}


def obtener_apellidos_desde_formulario():
    apellido_paterno = request.form.get("apellido_paterno", "").strip()
    apellido_materno = request.form.get("apellido_materno", "").strip()

    if apellido_paterno:
        return apellido_paterno, apellido_materno

    apellidos = request.form.get("apellidos", "").strip().split()

    if not apellidos:
        return "", ""

    apellido_paterno = apellidos[0]
    apellido_materno = " ".join(apellidos[1:]) if len(apellidos) > 1 else ""

    return apellido_paterno, apellido_materno


@admin_bp.route("/dashboard")
@role_required("ADMINISTRADOR")
def dashboard():
    hoy = date.today()
    inicio_mes = date(hoy.year, hoy.month, 1)

    stats = {
        "alumnos": Alumno.query.join(Usuario).filter(Usuario.activo.is_(True)).count(),
        "profesores": Profesor.query.join(Usuario).filter(Usuario.activo.is_(True)).count(),
        "materias": Materia.query.filter(Materia.activa.is_(True)).count(),
        "clases": Clase.query.filter(Clase.activa.is_(True)).count(),

        "clases_mes": Clase.query.filter(Clase.creado_en >= inicio_mes).count(),
        "usuarios_mes": Usuario.query.filter(Usuario.creado_en >= inicio_mes).count(),
        "clases_activas": Clase.query.filter(Clase.activa.is_(True)).count(),
        "clases_inactivas": Clase.query.filter(Clase.activa.is_(False)).count(),
    }

    return render_template("admin/dashboard.html", stats=stats)


@admin_bp.route("/usuarios/<tipo>")
@role_required("ADMINISTRADOR")
def usuarios(tipo):
    if tipo not in {"alumnos", "profesores"}:
        return render_template("errors/404.html"), 404

    rol_nombre = "ALUMNO" if tipo == "alumnos" else "PROFESOR"

    usuarios_lista = (
        Usuario.query
        .join(Rol)
        .filter(Rol.nombre == rol_nombre)
        .order_by(
            Usuario.apellido_paterno,
            Usuario.apellido_materno,
            Usuario.nombre
        )
        .all()
    )

    return render_template(
        "admin/usuarios.html",
        usuarios=usuarios_lista,
        tipo=tipo
    )


@admin_bp.route("/usuarios/<tipo>/nuevo", methods=["GET", "POST"])
@role_required("ADMINISTRADOR")
def crear_usuario(tipo):
    if tipo not in {"alumnos", "profesores"}:
        return render_template("errors/404.html"), 404

    usuario = Usuario(activo=True)
    perfil = Alumno() if tipo == "alumnos" else Profesor()

    return guardar_usuario(
        tipo=tipo,
        usuario=usuario,
        perfil=perfil,
        nuevo=True
    )


@admin_bp.route("/usuarios/<tipo>/<int:usuario_id>/editar", methods=["GET", "POST"])
@role_required("ADMINISTRADOR")
def editar_usuario(tipo, usuario_id):
    if tipo not in {"alumnos", "profesores"}:
        return render_template("errors/404.html"), 404

    usuario = Usuario.query.get_or_404(usuario_id)

    perfil = usuario.alumno if tipo == "alumnos" else usuario.profesor

    if perfil is None:
        return render_template("errors/404.html"), 404

    return guardar_usuario(
        tipo=tipo,
        usuario=usuario,
        perfil=perfil,
        nuevo=False
    )


def guardar_usuario(tipo, usuario, perfil, nuevo):
    carreras = (
        Carrera.query
        .filter(Carrera.activa.is_(True))
        .order_by(Carrera.nombre)
        .all()
    )

    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        identificador = request.form.get("identificador", "").strip()
        nombre = request.form.get("nombre", "").strip()
        password = request.form.get("password", "").strip()

        apellido_paterno, apellido_materno = obtener_apellidos_desde_formulario()

        if not correo or not identificador or not nombre or not apellido_paterno:
            flash("Completa los campos obligatorios.", "danger")
            return render_template(
                "admin/formulario_usuario.html",
                usuario=usuario,
                perfil=perfil,
                tipo=tipo,
                carreras=carreras
            )

        correo_duplicado = (
            Usuario.query
            .filter(
                Usuario.correo == correo,
                Usuario.id != (usuario.id or 0)
            )
            .first()
        )

        if correo_duplicado:
            flash("El correo ya está registrado.", "danger")
            return render_template(
                "admin/formulario_usuario.html",
                usuario=usuario,
                perfil=perfil,
                tipo=tipo,
                carreras=carreras
            )

        if tipo == "alumnos":
            matricula_duplicada = (
                Alumno.query
                .filter(
                    Alumno.matricula == identificador,
                    Alumno.id != (perfil.id or 0)
                )
                .first()
            )

            if matricula_duplicada:
                flash("La matrícula ya está registrada.", "danger")
                return render_template(
                    "admin/formulario_usuario.html",
                    usuario=usuario,
                    perfil=perfil,
                    tipo=tipo,
                    carreras=carreras
                )

            carrera_id = request.form.get("carrera_id")
            cuatrimestre = request.form.get("cuatrimestre")

            if not carrera_id or not cuatrimestre:
                flash("Selecciona la carrera y el cuatrimestre.", "danger")
                return render_template(
                    "admin/formulario_usuario.html",
                    usuario=usuario,
                    perfil=perfil,
                    tipo=tipo,
                    carreras=carreras
                )

        if tipo == "profesores":
            empleado_duplicado = (
                Profesor.query
                .filter(
                    Profesor.numero_empleado == identificador,
                    Profesor.id != (perfil.id or 0)
                )
                .first()
            )

            if empleado_duplicado:
                flash("El número de empleado ya está registrado.", "danger")
                return render_template(
                    "admin/formulario_usuario.html",
                    usuario=usuario,
                    perfil=perfil,
                    tipo=tipo,
                    carreras=carreras
                )

        usuario.nombre = nombre
        usuario.apellido_paterno = apellido_paterno
        usuario.apellido_materno = apellido_materno or None
        usuario.correo = correo
        usuario.activo = form_bool("activo")
        usuario.rol = get_role("ALUMNO" if tipo == "alumnos" else "PROFESOR")

        if password:
            usuario.password_hash = generate_password_hash(password)
        elif nuevo:
            usuario.password_hash = generate_password_hash(identificador)

        db.session.add(usuario)
        db.session.flush()

        perfil.usuario_id = usuario.id

        if tipo == "alumnos":
            perfil.matricula = identificador
            perfil.carrera_id = int(request.form.get("carrera_id"))
            perfil.cuatrimestre = int(request.form.get("cuatrimestre"))

        if tipo == "profesores":
            perfil.numero_empleado = identificador
            perfil.especialidad = request.form.get("especialidad", "").strip() or None

        db.session.add(perfil)
        db.session.commit()

        flash("Usuario guardado correctamente.", "success")
        return redirect(url_for("admin.usuarios", tipo=tipo))

    return render_template(
        "admin/formulario_usuario.html",
        usuario=usuario,
        perfil=perfil,
        tipo=tipo,
        carreras=carreras
    )


@admin_bp.route("/usuarios/<tipo>/<int:usuario_id>/desactivar", methods=["POST"])
@role_required("ADMINISTRADOR")
def desactivar_usuario(tipo, usuario_id):
    if tipo not in {"alumnos", "profesores"}:
        return render_template("errors/404.html"), 404

    usuario = Usuario.query.get_or_404(usuario_id)
    usuario.activo = False

    db.session.commit()

    flash("Usuario desactivado correctamente.", "success")
    return redirect(url_for("admin.usuarios", tipo=tipo))


@admin_bp.route("/carreras")
@role_required("ADMINISTRADOR")
def carreras():
    carreras_lista = Carrera.query.order_by(Carrera.nombre).all()

    return render_template(
        "admin/carreras.html",
        carreras=carreras_lista
    )


@admin_bp.route("/carreras/nueva", methods=["GET", "POST"])
@admin_bp.route("/carreras/<int:carrera_id>/editar", methods=["GET", "POST"])
@role_required("ADMINISTRADOR")
def formulario_carrera(carrera_id=None):
    carrera = (
        Carrera.query.get_or_404(carrera_id)
        if carrera_id
        else Carrera(activa=True)
    )

    if request.method == "POST":
        clave = request.form.get("clave", "").strip().upper()
        nombre = request.form.get("nombre", "").strip()

        if not clave or not nombre:
            flash("La clave y el nombre de la carrera son obligatorios.", "danger")
            return render_template(
                "admin/formulario_carrera.html",
                carrera=carrera
            )

        clave_duplicada = (
            Carrera.query
            .filter(
                Carrera.clave == clave,
                Carrera.id != (carrera.id or 0)
            )
            .first()
        )

        if clave_duplicada:
            flash("La clave de carrera ya existe.", "danger")
            return render_template(
                "admin/formulario_carrera.html",
                carrera=carrera
            )

        carrera.clave = clave
        carrera.nombre = nombre
        carrera.activa = form_bool("activa") or form_bool("activo")

        db.session.add(carrera)
        db.session.commit()

        flash("Carrera guardada correctamente.", "success")
        return redirect(url_for("admin.carreras"))

    return render_template(
        "admin/formulario_carrera.html",
        carrera=carrera
    )


@admin_bp.route("/materias")
@role_required("ADMINISTRADOR")
def materias():
    materias_lista = Materia.query.order_by(Materia.nombre).all()

    return render_template(
        "admin/materias.html",
        materias=materias_lista
    )


@admin_bp.route("/materias/nueva", methods=["GET", "POST"])
@admin_bp.route("/materias/<int:materia_id>/editar", methods=["GET", "POST"])
@role_required("ADMINISTRADOR")
def formulario_materia(materia_id=None):
    materia = (
        Materia.query.get_or_404(materia_id)
        if materia_id
        else Materia(activa=True)
    )

    if request.method == "POST":
        clave = request.form.get("clave", "").strip().upper()
        nombre = request.form.get("nombre", "").strip()

        if not clave or not nombre:
            flash("La clave y el nombre de la materia son obligatorios.", "danger")
            return render_template(
                "admin/formulario_materia.html",
                materia=materia
            )

        clave_duplicada = (
            Materia.query
            .filter(
                Materia.clave == clave,
                Materia.id != (materia.id or 0)
            )
            .first()
        )

        if clave_duplicada:
            flash("La clave de materia ya existe.", "danger")
            return render_template(
                "admin/formulario_materia.html",
                materia=materia
            )

        materia.clave = clave
        materia.nombre = nombre
        materia.descripcion = request.form.get("descripcion", "").strip() or None
        materia.activa = form_bool("activa") or form_bool("activo")

        db.session.add(materia)
        db.session.commit()

        flash("Materia guardada correctamente.", "success")
        return redirect(url_for("admin.materias"))

    return render_template(
        "admin/formulario_materia.html",
        materia=materia
    )


@admin_bp.route("/periodos")
@role_required("ADMINISTRADOR")
def periodos():
    periodos_lista = (
        PeriodoAcademico.query
        .order_by(PeriodoAcademico.fecha_inicio.desc())
        .all()
    )

    return render_template(
        "admin/periodos.html",
        periodos=periodos_lista
    )


@admin_bp.route("/periodos/nuevo", methods=["GET", "POST"])
@admin_bp.route("/periodos/<int:periodo_id>/editar", methods=["GET", "POST"])
@role_required("ADMINISTRADOR")
def formulario_periodo(periodo_id=None):
    periodo = (
        PeriodoAcademico.query.get_or_404(periodo_id)
        if periodo_id
        else PeriodoAcademico(activo=True)
    )

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        fecha_inicio_raw = request.form.get("fecha_inicio", "").strip()
        fecha_fin_raw = request.form.get("fecha_fin", "").strip()

        if not nombre or not fecha_inicio_raw or not fecha_fin_raw:
            flash("Completa el nombre y ambas fechas del periodo.", "danger")
            return render_template("admin/formulario_periodo.html", periodo=periodo)

        try:
            fecha_inicio = date.fromisoformat(fecha_inicio_raw)
            fecha_fin = date.fromisoformat(fecha_fin_raw)
        except ValueError:
            flash("Las fechas capturadas no son válidas.", "danger")
            return render_template("admin/formulario_periodo.html", periodo=periodo)

        if fecha_fin < fecha_inicio:
            flash("La fecha de fin no puede ser anterior a la fecha de inicio.", "danger")
            return render_template("admin/formulario_periodo.html", periodo=periodo)

        nombre_duplicado = (
            PeriodoAcademico.query
            .filter(
                PeriodoAcademico.nombre == nombre,
                PeriodoAcademico.id != (periodo.id or 0)
            )
            .first()
        )

        if nombre_duplicado:
            flash("Ya existe un periodo académico con ese nombre.", "danger")
            return render_template("admin/formulario_periodo.html", periodo=periodo)

        periodo.nombre = nombre
        periodo.fecha_inicio = fecha_inicio
        periodo.fecha_fin = fecha_fin
        periodo.activo = form_bool("activo")

        db.session.add(periodo)
        db.session.commit()

        flash("Periodo académico guardado correctamente.", "success")
        return redirect(url_for("admin.periodos"))

    return render_template(
        "admin/formulario_periodo.html",
        periodo=periodo
    )


@admin_bp.route("/clases")
@role_required("ADMINISTRADOR")
def clases():
    clases_lista = (
        Clase.query
        .order_by(Clase.id.desc())
        .all()
    )

    return render_template(
        "admin/clases.html",
        clases=clases_lista
    )


@admin_bp.route("/clases/nueva", methods=["GET", "POST"])
@admin_bp.route("/clases/<int:clase_id>/editar", methods=["GET", "POST"])
@role_required("ADMINISTRADOR")
def formulario_clase(clase_id=None):
    clase = (
        Clase.query.get_or_404(clase_id)
        if clase_id
        else Clase(activa=True)
    )

    materias = (
        Materia.query
        .filter(Materia.activa.is_(True))
        .order_by(Materia.nombre)
        .all()
    )

    periodos = (
        PeriodoAcademico.query
        .order_by(PeriodoAcademico.nombre)
        .all()
    )

    if request.method == "POST":
        materia_id = request.form.get("materia_id")
        periodo_id = request.form.get("periodo_id")

        nombre_grupo = (
            request.form.get("nombre_grupo")
            or request.form.get("grupo")
            or ""
        ).strip().upper()

        codigo_clase = (
            request.form.get("codigo_clase")
            or request.form.get("codigo")
            or ""
        ).strip().upper()

        if not materia_id or not periodo_id or not nombre_grupo:
            flash("Selecciona materia, periodo y nombre del grupo.", "danger")
            return render_template(
                "admin/formulario_clase.html",
                clase=clase,
                materias=materias,
                periodos=periodos
            )

        if not codigo_clase:
            codigo_clase = f"M{materia_id}-P{periodo_id}-{nombre_grupo}"

        codigo_duplicado = (
            Clase.query
            .filter(
                Clase.codigo_clase == codigo_clase,
                Clase.id != (clase.id or 0)
            )
            .first()
        )

        if codigo_duplicado:
            flash("El código de clase ya existe.", "danger")
            return render_template(
                "admin/formulario_clase.html",
                clase=clase,
                materias=materias,
                periodos=periodos
            )

        clase.materia_id = int(materia_id)
        clase.periodo_id = int(periodo_id)
        clase.codigo_clase = codigo_clase
        clase.nombre_grupo = nombre_grupo
        clase.descripcion = request.form.get("descripcion", "").strip() or None
        clase.activa = form_bool("activa") or form_bool("activo")

        db.session.add(clase)
        db.session.commit()

        flash("Clase guardada correctamente.", "success")
        return redirect(url_for("admin.clases"))

    return render_template(
        "admin/formulario_clase.html",
        clase=clase,
        materias=materias,
        periodos=periodos
    )


@admin_bp.route("/clases/<int:clase_id>/profesores", methods=["GET", "POST"])
@role_required("ADMINISTRADOR")
def asignar_profesor(clase_id):
    clase = Clase.query.get_or_404(clase_id)

    profesores = (
        Profesor.query
        .join(Usuario)
        .filter(Usuario.activo.is_(True))
        .order_by(
            Usuario.apellido_paterno,
            Usuario.apellido_materno,
            Usuario.nombre
        )
        .all()
    )

    profesores_asignados = {
        asignacion.profesor_id
        for asignacion in clase.profesores
    }

    if request.method == "POST":
        ids = {
            int(item)
            for item in request.form.getlist("profesores")
        }

        ClaseProfesor.query.filter_by(
            clase_id=clase.id
        ).delete(synchronize_session=False)

        for profesor_id in ids:
            db.session.add(
                ClaseProfesor(
                    clase_id=clase.id,
                    profesor_id=profesor_id,
                    es_titular=True
                )
            )

        db.session.commit()

        flash("Profesores asignados correctamente.", "success")
        return redirect(url_for("admin.clases"))

    return render_template(
        "admin/asignar_profesor.html",
        clase=clase,
        profesores=profesores,
        profesores_asignados=profesores_asignados
    )


@admin_bp.route("/clases/<int:clase_id>/alumnos", methods=["GET", "POST"])
@role_required("ADMINISTRADOR")
def asignar_alumnos(clase_id):
    clase = Clase.query.get_or_404(clase_id)

    alumnos = (
        Alumno.query
        .join(Usuario)
        .filter(Usuario.activo.is_(True))
        .order_by(
            Usuario.apellido_paterno,
            Usuario.apellido_materno,
            Usuario.nombre
        )
        .all()
    )

    alumnos_asignados = {
        inscripcion.alumno_id
        for inscripcion in clase.inscripciones
        if inscripcion.estado == "ACTIVO"
    }

    if request.method == "POST":
        seleccionados = {
            int(item)
            for item in request.form.getlist("alumnos")
        }

        for alumno in alumnos:
            inscripcion = Inscripcion.query.filter_by(
                clase_id=clase.id,
                alumno_id=alumno.id
            ).first()

            if alumno.id in seleccionados:
                if inscripcion:
                    inscripcion.estado = "ACTIVO"
                else:
                    db.session.add(
                        Inscripcion(
                            clase_id=clase.id,
                            alumno_id=alumno.id,
                            estado="ACTIVO"
                        )
                    )
            elif inscripcion:
                inscripcion.estado = "BAJA"

        db.session.commit()

        flash("Inscripciones actualizadas correctamente.", "success")
        return redirect(url_for("admin.clases"))

    return render_template(
        "admin/asignar_alumnos.html",
        clase=clase,
        alumnos=alumnos,
        alumnos_asignados=alumnos_asignados
    )


@admin_bp.route("/clases/<int:clase_id>/unidades")
@role_required("ADMINISTRADOR")
def unidades_clase(clase_id):
    """
    Vista de solo lectura para el administrador: ve las unidades de
    una clase y cuantos materiales tiene cada una. La creacion y
    edicion de unidades y materiales sigue siendo exclusiva del
    profesor que imparte la clase.
    """
    clase = Clase.query.get_or_404(clase_id)

    unidades = (
        Unidad.query
        .filter_by(clase_id=clase.id)
        .order_by(Unidad.orden)
        .all()
    )

    return render_template(
        "admin/unidades_clase.html",
        clase=clase,
        unidades=unidades
    )


@admin_bp.route("/unidades/<int:unidad_id>/materiales")
@role_required("ADMINISTRADOR")
def materiales_unidad(unidad_id):
    """
    Vista de solo lectura para el administrador: ve los materiales de
    una unidad, quien los creo y con quien estan compartidos.
    """
    unidad = Unidad.query.get_or_404(unidad_id)

    return render_template(
        "admin/materiales_unidad.html",
        unidad=unidad
    )
````

## File: LMS-main/routes/alumno.py
````python
from datetime import datetime

from flask import (
    Blueprint,
    abort,
    current_app,
    render_template,
    send_from_directory,
)
from flask_login import current_user

from extensions import db
from models import (
    Alumno,
    Clase,
    ConsultaMaterial,
    Inscripcion,
    Material,
    MaterialAlumno,
    RecursoMaterial,
    Unidad,
)
from routes.decorators import role_required


alumno_bp = Blueprint("alumno", __name__, url_prefix="/alumno")


def current_alumno():
    return Alumno.query.filter_by(
        usuario_id=current_user.id
    ).first_or_404()


def upload_folder():
    return current_app.config.get(
        "UPLOAD_FOLDER",
        "uploads/materiales"
    )


def alumno_tiene_inscripcion_activa(alumno_id, clase_id):
    return (
        Inscripcion.query
        .join(Clase)
        .filter(
            Inscripcion.clase_id == clase_id,
            Inscripcion.alumno_id == alumno_id,
            Inscripcion.estado == "ACTIVO",
            Clase.activa.is_(True)
        )
        .first()
        is not None
    )


def alumno_tiene_material_asignado(alumno_id, material_id):
    return (
        MaterialAlumno.query
        .filter_by(
            alumno_id=alumno_id,
            material_id=material_id
        )
        .first()
        is not None
    )


def alumno_can_access(material, alumno):
    if material is None:
        return False

    if material.estado != "PUBLICADO":
        return False

    if not material.activo:
        return False

    if not material.unidad or not material.unidad.clase:
        return False

    clase = material.unidad.clase

    if not clase.activa:
        return False

    if not alumno_tiene_inscripcion_activa(
        alumno_id=alumno.id,
        clase_id=clase.id
    ):
        return False

    if material.alcance == "TODA_LA_CLASE":
        return True

    if material.alcance == "ALUMNOS_SELECCIONADOS":
        return alumno_tiene_material_asignado(
            alumno_id=alumno.id,
            material_id=material.id
        )

    return False


def registrar_consulta(material, alumno):
    consulta = ConsultaMaterial.query.filter_by(
        material_id=material.id,
        alumno_id=alumno.id
    ).first()

    ahora = datetime.utcnow()

    if consulta:
        consulta.ultima_consulta = ahora
        consulta.numero_consultas += 1
    else:
        consulta = ConsultaMaterial(
            material_id=material.id,
            alumno_id=alumno.id,
            primera_consulta=ahora,
            ultima_consulta=ahora,
            numero_consultas=1
        )
        db.session.add(consulta)

    db.session.commit()


def obtener_inscripciones_activas(alumno):
    return (
        Inscripcion.query
        .join(Clase)
        .filter(
            Inscripcion.alumno_id == alumno.id,
            Inscripcion.estado == "ACTIVO",
            Clase.activa.is_(True)
        )
        .order_by(Clase.id.desc())
        .all()
    )


def obtener_materiales_disponibles(alumno, clase_id=None):
    query = (
        Material.query
        .join(Unidad, Unidad.id == Material.unidad_id)
        .join(Clase, Clase.id == Unidad.clase_id)
        .filter(
            Material.estado == "PUBLICADO",
            Material.activo.is_(True),
            Clase.activa.is_(True)
        )
    )

    if clase_id is not None:
        query = query.filter(Unidad.clase_id == clase_id)
    else:
        inscripciones = obtener_inscripciones_activas(alumno)
        clases_ids = [
            inscripcion.clase_id
            for inscripcion in inscripciones
        ]

        if not clases_ids:
            return []

        query = query.filter(Unidad.clase_id.in_(clases_ids))

    materiales_base = (
        query
        .order_by(Material.fecha_publicacion.desc(), Material.id.desc())
        .all()
    )

    return [
        material
        for material in materiales_base
        if alumno_can_access(material, alumno)
    ]


def obtener_unidades_con_materiales(alumno, clase_id):
    """
    Organiza los materiales disponibles de una clase por Unidad,
    igual que los ve el profesor, para que el alumno tenga la misma
    estructura de contenidos.
    """
    unidades = (
        Unidad.query
        .filter_by(clase_id=clase_id, activa=True)
        .order_by(Unidad.orden)
        .all()
    )

    resultado = []

    for unidad in unidades:
        materiales_unidad = [
            material
            for material in unidad.materiales
            if alumno_can_access(material, alumno)
        ]

        if materiales_unidad:
            resultado.append((unidad, materiales_unidad))

    return resultado


# =============================================================================
# RUTAS DEL ALUMNO
# =============================================================================

@alumno_bp.route("/dashboard")
@role_required("ALUMNO")
def dashboard():
    alumno = current_alumno()

    inscripciones = obtener_inscripciones_activas(alumno)

    materiales = obtener_materiales_disponibles(alumno)

    consultas = (
        ConsultaMaterial.query
        .filter(ConsultaMaterial.alumno_id == alumno.id)
        .all()
    )

    return render_template(
        "alumno/dashboard.html",
        alumno=alumno,
        inscripciones=inscripciones,
        materiales=materiales,
        consultas=consultas
    )


@alumno_bp.route("/clases")
@role_required("ALUMNO")
def clases():
    alumno = current_alumno()

    inscripciones = obtener_inscripciones_activas(alumno)

    return render_template(
        "alumno/clases.html",
        alumno=alumno,
        inscripciones=inscripciones
    )


@alumno_bp.route("/clases/<int:clase_id>")
@role_required("ALUMNO")
def detalle_clase(clase_id):
    alumno = current_alumno()

    inscripcion = (
        Inscripcion.query
        .join(Clase)
        .filter(
            Inscripcion.clase_id == clase_id,
            Inscripcion.alumno_id == alumno.id,
            Inscripcion.estado == "ACTIVO",
            Clase.activa.is_(True)
        )
        .first_or_404()
    )

    unidades_materiales = obtener_unidades_con_materiales(
        alumno=alumno,
        clase_id=clase_id
    )

    return render_template(
        "alumno/detalle_clase.html",
        alumno=alumno,
        clase=inscripcion.clase,
        unidades_materiales=unidades_materiales
    )


@alumno_bp.route("/materiales/<int:material_id>")
@role_required("ALUMNO")
def material(material_id):
    alumno = current_alumno()

    material_obj = Material.query.get_or_404(material_id)

    if not alumno_can_access(material_obj, alumno):
        abort(403)

    registrar_consulta(
        material=material_obj,
        alumno=alumno
    )

    return render_template(
        "alumno/material.html",
        alumno=alumno,
        material=material_obj
    )


@alumno_bp.route("/portada/<int:material_id>")
@role_required("ALUMNO")
def ver_portada(material_id):
    """
    Sirve la imagen de portada de un material si el alumno tiene acceso.
    """
    alumno = current_alumno()
    material = Material.query.get_or_404(material_id)

    # Verificar que el alumno pueda acceder al material
    if not alumno_can_access(material, alumno):
        abort(403)

    # Verificar que el material tenga portada
    if not material.portada_ruta:
        abort(404)

    # Servir el archivo desde la carpeta de uploads
    return send_from_directory(
        upload_folder(),
        material.portada_ruta,
        as_attachment=False
    )


@alumno_bp.route("/recursos/<int:recurso_id>/ver")
@role_required("ALUMNO")
def ver_recurso(recurso_id):
    alumno = current_alumno()

    recurso = RecursoMaterial.query.get_or_404(recurso_id)

    if not alumno_can_access(recurso.material, alumno):
        abort(403)

    return send_from_directory(
        upload_folder(),
        recurso.ubicacion,
        as_attachment=False
    )


@alumno_bp.route("/recursos/<int:recurso_id>/descargar")
@role_required("ALUMNO")
def descargar_recurso(recurso_id):
    alumno = current_alumno()

    recurso = RecursoMaterial.query.get_or_404(recurso_id)

    if not alumno_can_access(recurso.material, alumno):
        abort(403)

    if not recurso.material.permite_descarga:
        abort(403)

    return send_from_directory(
        upload_folder(),
        recurso.ubicacion,
        as_attachment=True,
        download_name=recurso.nombre_original
    )
````

## File: LMS-main/routes/auth.py
````python
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash

from extensions import db
from models import Usuario


auth_bp = Blueprint("auth", __name__)


ROUTE_ROLES = {
    "alumno": (
        "ALUMNO",
        "Inicio de sesión para alumnos",
        "alumno.dashboard"
    ),
    "profesor": (
        "PROFESOR",
        "Inicio de sesión para profesores",
        "profesor.dashboard"
    ),
    "administrador": (
        "ADMINISTRADOR",
        "Acceso administrativo",
        "admin.dashboard"
    ),
}


def usuario_tiene_rol(usuario, rol_esperado):
    return (
        usuario
        and usuario.rol
        and usuario.rol.nombre == rol_esperado
    )


def dashboard_por_rol(usuario):
    if not usuario or not usuario.rol:
        return "bienvenida"

    rol = usuario.rol.nombre

    if rol == "ADMINISTRADOR":
        return "admin.dashboard"

    if rol == "PROFESOR":
        return "profesor.dashboard"

    if rol == "ALUMNO":
        return "alumno.dashboard"

    return "bienvenida"


@auth_bp.route("/login/<tipo_usuario>", methods=["GET", "POST"])
def login_tipo(tipo_usuario):
    config = ROUTE_ROLES.get(tipo_usuario)

    if config is None:
        return render_template("errors/404.html"), 404

    rol_esperado, titulo, destino = config

    if current_user.is_authenticated:
        if usuario_tiene_rol(current_user, rol_esperado):
            return redirect(url_for(destino))

        return redirect(url_for(dashboard_por_rol(current_user)))

    if request.method == "POST":
        correo = request.form.get("correo", "").strip().lower()
        password = request.form.get("password", "")

        usuario = Usuario.query.filter_by(correo=correo).first()

        credenciales_validas = (
            usuario
            and usuario.activo
            and usuario_tiene_rol(usuario, rol_esperado)
            and check_password_hash(usuario.password_hash, password)
        )

        if credenciales_validas:
            usuario.ultimo_acceso = datetime.utcnow()
            db.session.commit()

            login_user(usuario)

            flash("Inicio de sesión correcto.", "success")
            return redirect(url_for(destino))

        flash("Correo o contraseña incorrectos.", "danger")

    return render_template(
        "auth/login.html",
        tipo_usuario=tipo_usuario,
        titulo=titulo
    )


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Sesión cerrada correctamente.", "success")
    return redirect(url_for("bienvenida"))
````

## File: LMS-main/routes/decorators.py
````python
from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(403)

            if not current_user.activo:
                abort(403)

            if not current_user.rol:
                abort(403)

            if current_user.rol.nombre not in roles:
                abort(403)

            return view(*args, **kwargs)

        return wrapped

    return decorator
````

## File: LMS-main/routes/profesor.py
````python
from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from flask_login import current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import (
    Alumno,
    Clase,
    ClaseProfesor,
    ConsultaMaterial,
    Inscripcion,
    Material,
    MaterialAlumno,
    MaterialColaborador,
    Profesor,
    RecursoMaterial,
    Unidad,
    Usuario,
)
from routes.decorators import role_required


profesor_bp = Blueprint("profesor", __name__, url_prefix="/profesor")


USKOV_FIELDS = [
    "introduccion",
    "objetivo",
    "metodologia_trabajo",
    "detalles_material",
    "referencias_bibliograficas",
    "conclusion",
]


DEFAULT_ALLOWED_EXTENSIONS = {
    "pdf",
    "png",
    "jpg",
    "jpeg",
    "gif",
    "webp",
    "mp4",
    "webm",
    "mp3",
    "wav",
    "doc",
    "docx",
    "ppt",
    "pptx",
}


def current_profesor():
    return Profesor.query.filter_by(
        usuario_id=current_user.id
    ).first_or_404()


def profesor_tiene_clase(profesor_id, clase_id):
    return ClaseProfesor.query.filter_by(
        profesor_id=profesor_id,
        clase_id=clase_id
    ).first() is not None


def profesor_tiene_unidad(profesor_id, unidad_id):
    return (
        Unidad.query
        .join(ClaseProfesor, ClaseProfesor.clase_id == Unidad.clase_id)
        .filter(
            Unidad.id == unidad_id,
            ClaseProfesor.profesor_id == profesor_id
        )
        .first()
        is not None
    )


def profesor_clase_or_404(clase_id):
    profesor = current_profesor()

    clase = (
        Clase.query
        .join(ClaseProfesor, ClaseProfesor.clase_id == Clase.id)
        .filter(
            Clase.id == clase_id,
            ClaseProfesor.profesor_id == profesor.id
        )
        .first_or_404()
    )

    return profesor, clase


def profesor_unidad_or_404(unidad_id):
    profesor = current_profesor()

    unidad = (
        Unidad.query
        .join(ClaseProfesor, ClaseProfesor.clase_id == Unidad.clase_id)
        .filter(
            Unidad.id == unidad_id,
            ClaseProfesor.profesor_id == profesor.id
        )
        .first_or_404()
    )

    return profesor, unidad


def profesor_material_propio_or_404(material_id):
    """
    Para acciones de gestion (editar, publicar, archivar, compartir):
    SOLO el profesor que creo el material puede hacerlo. Compartir un
    material no le da permisos de edicion a nadie mas.
    """
    profesor = current_profesor()

    material = Material.query.filter_by(
        id=material_id,
        profesor_id=profesor.id
    ).first_or_404()

    return profesor, material


def profesor_material_visible_or_404(material_id):
    """
    Para VER un material (detalle, recursos): el dueno, o cualquier
    profesor que el dueno haya autorizado explicitamente como
    colaborador. Cualquier otro profesor recibe 403.
    """
    profesor = current_profesor()
    material = Material.query.get_or_404(material_id)

    if not material.es_accesible_por_profesor(profesor.id):
        abort(403)

    return profesor, material


def allowed_file(filename):
    if not filename or "." not in filename:
        return False

    extension = filename.rsplit(".", 1)[1].lower()

    allowed_extensions = current_app.config.get(
        "ALLOWED_EXTENSIONS",
        DEFAULT_ALLOWED_EXTENSIONS
    )

    return extension in allowed_extensions


def resource_type(filename, mimetype=None):
    extension = filename.rsplit(".", 1)[-1].lower()

    if extension == "pdf":
        return "PDF"

    if extension in {"png", "jpg", "jpeg", "gif", "webp"}:
        return "IMAGEN"

    if extension in {"mp4", "webm"}:
        return "VIDEO"

    if extension in {"mp3", "wav"}:
        return "AUDIO"

    if extension in {"ppt", "pptx"}:
        return "PRESENTACION"

    return "DOCUMENTO"


def form_bool(nombre):
    return request.form.get(nombre) in {"on", "true", "1", "si", "si"}


def clases_del_profesor(profesor_id, solo_activas=False):
    consulta = (
        Clase.query
        .join(ClaseProfesor, ClaseProfesor.clase_id == Clase.id)
        .filter(ClaseProfesor.profesor_id == profesor_id)
    )

    if solo_activas:
        consulta = consulta.filter(Clase.activa.is_(True))

    return (
        consulta
        .order_by(Clase.id.desc())
        .all()
    )


def unidades_del_profesor(profesor_id):
    """Todas las unidades de todas las clases que imparte el profesor,
    usadas para el selector al mover/crear un material."""
    return (
        Unidad.query
        .join(ClaseProfesor, ClaseProfesor.clase_id == Unidad.clase_id)
        .filter(
            ClaseProfesor.profesor_id == profesor_id,
            Unidad.activa.is_(True)
        )
        .order_by(Unidad.clase_id, Unidad.orden)
        .all()
    )


def alumnos_activos_de_clase(clase_id):
    return (
        Alumno.query
        .join(Inscripcion, Inscripcion.alumno_id == Alumno.id)
        .join(Usuario, Usuario.id == Alumno.usuario_id)
        .filter(
            Inscripcion.clase_id == clase_id,
            Inscripcion.estado == "ACTIVO",
            Usuario.activo.is_(True)
        )
        .order_by(
            Usuario.apellido_paterno,
            Usuario.apellido_materno,
            Usuario.nombre
        )
        .all()
    )


@profesor_bp.route("/dashboard")
@role_required("PROFESOR")
def dashboard():
    profesor = current_profesor()

    clases = clases_del_profesor(
        profesor_id=profesor.id,
        solo_activas=True
    )

    materiales = Material.query.filter_by(
        profesor_id=profesor.id
    ).count()

    publicados = Material.query.filter_by(
        profesor_id=profesor.id,
        estado="PUBLICADO"
    ).count()

    compartidos_conmigo = MaterialColaborador.query.filter_by(
        profesor_id=profesor.id
    ).count()

    return render_template(
        "profesor/dashboard.html",
        clases=clases,
        materiales=materiales,
        publicados=publicados,
        compartidos_conmigo=compartidos_conmigo
    )


@profesor_bp.route("/clases")
@role_required("PROFESOR")
def clases():
    profesor = current_profesor()

    clases_lista = clases_del_profesor(
        profesor_id=profesor.id,
        solo_activas=False
    )

    return render_template(
        "profesor/clases.html",
        clases=clases_lista
    )


@profesor_bp.route("/clases/<int:clase_id>")
@role_required("PROFESOR")
def detalle_clase(clase_id):
    profesor, clase = profesor_clase_or_404(clase_id)

    inscripciones = (
        Inscripcion.query
        .join(Alumno, Alumno.id == Inscripcion.alumno_id)
        .join(Usuario, Usuario.id == Alumno.usuario_id)
        .filter(
            Inscripcion.clase_id == clase.id,
            Inscripcion.estado == "ACTIVO"
        )
        .order_by(
            Usuario.apellido_paterno,
            Usuario.apellido_materno,
            Usuario.nombre
        )
        .all()
    )

    unidades = (
        Unidad.query
        .filter_by(clase_id=clase.id)
        .order_by(Unidad.orden)
        .all()
    )

    return render_template(
        "profesor/detalle_clase.html",
        clase=clase,
        inscripciones=inscripciones,
        unidades=unidades
    )


@profesor_bp.route("/clases/<int:clase_id>/unidades/nueva", methods=["GET", "POST"])
@profesor_bp.route("/unidades/<int:unidad_id>/editar", methods=["GET", "POST"])
@role_required("PROFESOR")
def formulario_unidad(clase_id=None, unidad_id=None):
    if unidad_id:
        profesor, unidad = profesor_unidad_or_404(unidad_id)
        clase = unidad.clase
    else:
        profesor, clase = profesor_clase_or_404(clase_id)
        unidad = Unidad(clase_id=clase.id, activa=True)

    if request.method == "POST":
        titulo = request.form.get("titulo", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        orden = request.form.get("orden", "").strip()

        if not titulo:
            flash("El titulo de la unidad es obligatorio.", "danger")
            return render_template("profesor/formulario_unidad.html", unidad=unidad, clase=clase)

        unidad.clase_id = clase.id
        unidad.titulo = titulo
        unidad.descripcion = descripcion or None
        unidad.orden = int(orden) if orden.isdigit() else (unidad.orden or 1)
        unidad.activa = form_bool("activa") or not unidad.id

        db.session.add(unidad)
        db.session.commit()

        flash("Unidad guardada correctamente.", "success")
        return redirect(url_for("profesor.detalle_clase", clase_id=clase.id))

    return render_template(
        "profesor/formulario_unidad.html",
        unidad=unidad,
        clase=clase
    )


@profesor_bp.route("/unidades/<int:unidad_id>")
@role_required("PROFESOR")
def detalle_unidad(unidad_id):
    profesor, unidad = profesor_unidad_or_404(unidad_id)

    materiales = (
        Material.query
        .filter_by(unidad_id=unidad.id)
        .order_by(Material.creado_en.desc())
        .all()
    )

    return render_template(
        "profesor/detalle_unidad.html",
        unidad=unidad,
        materiales=materiales
    )


@profesor_bp.route("/materiales")
@role_required("PROFESOR")
def materiales():
    profesor = current_profesor()

    lista = (
        Material.query
        .filter_by(profesor_id=profesor.id)
        .order_by(Material.actualizado_en.desc())
        .all()
    )

    return render_template(
        "profesor/materiales.html",
        materiales=lista
    )


@profesor_bp.route("/materiales/compartidos")
@role_required("PROFESOR")
def materiales_compartidos():
    profesor = current_profesor()

    autorizaciones = (
        MaterialColaborador.query
        .filter_by(profesor_id=profesor.id)
        .join(Material)
        .order_by(MaterialColaborador.autorizado_en.desc())
        .all()
    )

    return render_template(
        "profesor/materiales_compartidos.html",
        autorizaciones=autorizaciones
    )


@profesor_bp.route("/unidades/<int:unidad_id>/materiales/nuevo", methods=["GET", "POST"])
@role_required("PROFESOR")
def crear_material(unidad_id):
    profesor, unidad = profesor_unidad_or_404(unidad_id)

    material = Material(
        unidad_id=unidad.id,
        profesor_id=profesor.id,
        permite_descarga=False,
        alcance="TODA_LA_CLASE",
        estado="BORRADOR",
        activo=True
    )

    alumnos = alumnos_activos_de_clase(unidad.clase_id)

    return guardar_material(
        material=material,
        unidad=unidad,
        alumnos=alumnos,
        nuevo=True
    )


@profesor_bp.route("/materiales/<int:material_id>/editar", methods=["GET", "POST"])
@role_required("PROFESOR")
def editar_material(material_id):
    profesor, material = profesor_material_propio_or_404(material_id)
    unidad = material.unidad
    alumnos = alumnos_activos_de_clase(unidad.clase_id)

    return guardar_material(
        material=material,
        unidad=unidad,
        alumnos=alumnos,
        nuevo=False
    )


def guardar_material(material, unidad, alumnos, nuevo):
    if request.method == "POST":
        errores = []

        titulo = request.form.get("titulo", "").strip()

        if not titulo:
            errores.append("El titulo del material es obligatorio.")

        for campo in USKOV_FIELDS:
            if not request.form.get(campo, "").strip():
                errores.append("Todas las secciones de la metodologia Uskov son obligatorias.")
                break

        alcance = request.form.get("alcance", "TODA_LA_CLASE")

        if alcance not in {"TODA_LA_CLASE", "ALUMNOS_SELECCIONADOS"}:
            errores.append("El alcance seleccionado no es valido.")

        alumnos_seleccionados = {
            int(item)
            for item in request.form.getlist("alumnos")
            if item.isdigit()
        }

        alumnos_permitidos = {
            alumno.id
            for alumno in alumnos
        }

        if alcance == "ALUMNOS_SELECCIONADOS":
            if not alumnos_seleccionados:
                errores.append("Selecciona al menos un alumno.")

            if not alumnos_seleccionados.issubset(alumnos_permitidos):
                errores.append("Solo puedes seleccionar alumnos inscritos en la clase.")

        uploaded_files = [
            archivo
            for archivo in request.files.getlist("recursos")
            if archivo and archivo.filename
        ]

        portada = request.files.get("portada")

        archivos_a_validar = uploaded_files.copy()

        if portada and portada.filename:
            archivos_a_validar.append(portada)

        for archivo in archivos_a_validar:
            if not allowed_file(archivo.filename):
                errores.append("Hay archivos con extension no permitida.")
                break

        if errores:
            for error in errores:
                flash(error, "danger")

            return render_template(
                "profesor/creacion.html" if nuevo else "profesor/editar_material.html",
                material=material,
                unidad=unidad,
                alumnos=alumnos
            )

        material.unidad_id = unidad.id
        material.titulo = titulo
        material.descripcion_corta = request.form.get("descripcion_corta", "").strip() or None

        material.introduccion = request.form["introduccion"].strip()
        material.objetivo = request.form["objetivo"].strip()
        material.metodologia_trabajo = request.form["metodologia_trabajo"].strip()
        material.detalles_material = request.form["detalles_material"].strip()
        material.referencias_bibliograficas = request.form["referencias_bibliograficas"].strip()
        material.conclusion = request.form["conclusion"].strip()

        material.alcance = alcance
        material.permite_descarga = form_bool("permite_descarga")

        if request.form.get("accion") == "publicar":
            material.estado = "PUBLICADO"
            material.fecha_publicacion = material.fecha_publicacion or datetime.utcnow()
        else:
            material.estado = "BORRADOR"

        material.activo = True

        db.session.add(material)
        db.session.flush()

        actualizar_alumnos_asignados(
            material=material,
            alcance=alcance,
            alumnos_seleccionados=alumnos_seleccionados
        )

        save_uploads(
            material=material,
            portada=portada,
            uploaded_files=uploaded_files
        )

        db.session.commit()

        flash("Material guardado correctamente.", "success")

        return redirect(
            url_for(
                "profesor.detalle_material",
                material_id=material.id
            )
        )

    return render_template(
        "profesor/creacion.html" if nuevo else "profesor/editar_material.html",
        material=material,
        unidad=unidad,
        alumnos=alumnos
    )


def actualizar_alumnos_asignados(material, alcance, alumnos_seleccionados):
    MaterialAlumno.query.filter_by(
        material_id=material.id
    ).delete(synchronize_session=False)

    if alcance != "ALUMNOS_SELECCIONADOS":
        return

    for alumno_id in alumnos_seleccionados:
        db.session.add(
            MaterialAlumno(
                material_id=material.id,
                alumno_id=alumno_id
            )
        )


def save_uploads(material, portada, uploaded_files):
    upload_folder = current_app.config.get("UPLOAD_FOLDER", "uploads/materiales")

    target = Path(upload_folder) / str(material.id)
    target.mkdir(parents=True, exist_ok=True)

    if portada and portada.filename and allowed_file(portada.filename):
        nombre_seguro = secure_filename(portada.filename)
        destino = target / nombre_seguro

        portada.save(destino)

        material.portada_ruta = f"{material.id}/{nombre_seguro}"

    start = len(material.recursos)

    for index, archivo in enumerate(uploaded_files, start=start + 1):
        nombre_seguro = secure_filename(archivo.filename)
        destino = target / nombre_seguro

        archivo.seek(0, 2)
        tamanio = archivo.tell()
        archivo.seek(0)

        archivo.save(destino)

        db.session.add(
            RecursoMaterial(
                material_id=material.id,
                tipo=resource_type(nombre_seguro, archivo.mimetype),
                nombre_original=archivo.filename,
                ubicacion=f"{material.id}/{nombre_seguro}",
                mime_type=archivo.mimetype,
                tamanio_bytes=tamanio,
                descripcion=request.form.get("descripcion_recurso", "").strip() or None,
                texto_alternativo=request.form.get("texto_alternativo", "").strip() or None,
                orden=index
            )
        )


@profesor_bp.route("/materiales/<int:material_id>")
@role_required("PROFESOR")
def detalle_material(material_id):
    profesor, material = profesor_material_visible_or_404(material_id)

    es_dueno = material.profesor_id == profesor.id

    return render_template(
        "profesor/detalle_material.html",
        material=material,
        es_dueno=es_dueno
    )


@profesor_bp.route("/materiales/<int:material_id>/compartir", methods=["GET", "POST"])
@role_required("PROFESOR")
def compartir_material(material_id):
    """
    Solo el profesor dueno del material puede autorizar (o quitar la
    autorizacion) a otros profesores para verlo y usarlo.
    """
    profesor, material = profesor_material_propio_or_404(material_id)

    otros_profesores = (
        Profesor.query
        .join(Usuario)
        .filter(
            Usuario.activo.is_(True),
            Profesor.id != profesor.id
        )
        .order_by(
            Usuario.apellido_paterno,
            Usuario.apellido_materno,
            Usuario.nombre
        )
        .all()
    )

    autorizados = {
        colaborador.profesor_id
        for colaborador in material.colaboradores
    }

    if request.method == "POST":
        seleccionados = {
            int(item)
            for item in request.form.getlist("colaboradores")
            if item.isdigit()
        }

        MaterialColaborador.query.filter_by(
            material_id=material.id
        ).delete(synchronize_session=False)

        for profesor_id in seleccionados:
            db.session.add(
                MaterialColaborador(
                    material_id=material.id,
                    profesor_id=profesor_id
                )
            )

        db.session.commit()

        flash("Autorizaciones de material actualizadas correctamente.", "success")
        return redirect(url_for("profesor.detalle_material", material_id=material.id))

    return render_template(
        "profesor/compartir_material.html",
        material=material,
        otros_profesores=otros_profesores,
        autorizados=autorizados
    )


@profesor_bp.route("/materiales/<int:material_id>/publicar", methods=["POST"])
@role_required("PROFESOR")
def publicar_material(material_id):
    _, material = profesor_material_propio_or_404(material_id)

    material.estado = "PUBLICADO"
    material.fecha_publicacion = material.fecha_publicacion or datetime.utcnow()

    db.session.commit()

    flash("Material publicado correctamente.", "success")

    return redirect(
        url_for(
            "profesor.detalle_material",
            material_id=material.id
        )
    )


@profesor_bp.route("/materiales/<int:material_id>/archivar", methods=["POST"])
@role_required("PROFESOR")
def archivar_material(material_id):
    _, material = profesor_material_propio_or_404(material_id)

    material.estado = "ARCHIVADO"

    db.session.commit()

    flash("Material archivado correctamente.", "success")

    return redirect(
        url_for("profesor.materiales")
    )


@profesor_bp.route("/uploads/<path:filename>")
@role_required("PROFESOR")
def archivo(filename):
    """
    Correccion de seguridad (IDOR): antes cualquier profesor
    autenticado podia leer cualquier archivo de cualquier material
    con solo conocer/adivinar la ruta. Ahora se verifica que el
    material dueno del archivo sea propio o este autorizado como
    colaborador antes de servir el archivo.
    """
    profesor = current_profesor()

    material_id_str = filename.split("/", 1)[0]

    if not material_id_str.isdigit():
        abort(404)

    material = Material.query.get_or_404(int(material_id_str))

    if not material.es_accesible_por_profesor(profesor.id):
        abort(403)

    upload_folder = current_app.config.get("UPLOAD_FOLDER", "uploads/materiales")

    return send_from_directory(
        upload_folder,
        filename
    )
````

## File: LMS-main/static/css/admin/admin-layout.css
````css
:root {
    --admin-primary: #0b4f9c;
    --admin-primary-dark: #083b73;
    --admin-secondary: #0f9f8f;
    --admin-bg: #f4f7fb;
    --admin-surface: #ffffff;
    --admin-text: #1f2937;
    --admin-muted: #6b7280;
    --admin-border: #dbe3ef;
    --admin-danger: #dc2626;
    --admin-success: #16a34a;
    --admin-warning: #d97706;
    --admin-shadow: 0 12px 30px rgba(15, 23, 42, 0.08);
}

* {
    box-sizing: border-box;
}

body {
    margin: 0;
    font-family: Arial, Helvetica, sans-serif;
    background: var(--admin-bg);
    color: var(--admin-text);
}

.admin-shell {
    display: flex;
    min-height: 100vh;
}

.admin-sidebar {
    width: 280px;
    background: linear-gradient(180deg, var(--admin-primary), var(--admin-primary-dark));
    color: white;
    display: flex;
    flex-direction: column;
    position: fixed;
    inset: 0 auto 0 0;
    z-index: 20;
    transition: transform 0.25s ease;
}

.sidebar-brand {
    display: flex;
    gap: 14px;
    align-items: center;
    padding: 24px;
    border-bottom: 1px solid rgba(255, 255, 255, 0.16);
}

.brand-icon {
    width: 48px;
    height: 48px;
    border-radius: 14px;
    background: white;
    color: var(--admin-primary);
    display: grid;
    place-items: center;
    font-weight: 800;
}

.sidebar-brand strong,
.sidebar-brand span {
    display: block;
}

.sidebar-brand span {
    font-size: 13px;
    opacity: 0.85;
}

.sidebar-nav {
    padding: 18px 14px;
    display: grid;
    gap: 8px;
}

.sidebar-link {
    display: flex;
    gap: 12px;
    align-items: center;
    color: white;
    text-decoration: none;
    padding: 13px 14px;
    border-radius: 12px;
    font-weight: 600;
    transition: background 0.2s ease, transform 0.2s ease;
}

.sidebar-link:hover,
.sidebar-link.active {
    background: rgba(255, 255, 255, 0.16);
    transform: translateX(3px);
}

.sidebar-footer {
    margin-top: auto;
    padding: 20px 24px;
    border-top: 1px solid rgba(255, 255, 255, 0.16);
}

.sidebar-footer p {
    margin: 0 0 4px;
    font-weight: 700;
}

.sidebar-footer small {
    display: block;
    opacity: 0.8;
    word-break: break-word;
}

.logout-link {
    display: inline-block;
    margin-top: 14px;
    color: white;
    text-decoration: none;
    font-weight: 700;
    font-size: 14px;
}

.admin-main {
    flex: 1;
    margin-left: 280px;
    min-width: 0;
}

.admin-topbar {
    height: 72px;
    background: white;
    border-bottom: 1px solid var(--admin-border);
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 0 28px;
    position: sticky;
    top: 0;
    z-index: 10;
}

.admin-topbar strong,
.admin-topbar span {
    display: block;
}

.admin-topbar span {
    color: var(--admin-muted);
    font-size: 14px;
}

.sidebar-toggle {
    display: none;
    border: 0;
    background: var(--admin-primary);
    color: white;
    border-radius: 10px;
    width: 42px;
    height: 42px;
    cursor: pointer;
    font-size: 20px;
}

.admin-content {
    padding: 28px;
}

.section-head {
    margin-bottom: 22px;
}

.section-head.row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
}

.section-head h1,
.section-head h2 {
    margin: 0 0 6px;
    color: var(--admin-text);
}

.section-head p {
    margin: 0;
    color: var(--admin-muted);
}

.button,
button {
    border: 0;
    background: var(--admin-primary);
    color: white;
    padding: 11px 16px;
    border-radius: 10px;
    text-decoration: none;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
}

.button:hover,
button:hover {
    background: var(--admin-primary-dark);
}

.button.secondary {
    background: #e8eef7;
    color: var(--admin-primary);
}

.button.secondary:hover {
    background: #dbe7f8;
}

.table-wrap {
    background: white;
    border-radius: 18px;
    box-shadow: var(--admin-shadow);
    border: 1px solid var(--admin-border);
    overflow-x: auto;
}

table {
    width: 100%;
    border-collapse: collapse;
    min-width: 760px;
}

th {
    background: #f8fafc;
    color: #334155;
    font-size: 14px;
    text-align: left;
    padding: 15px;
    border-bottom: 1px solid var(--admin-border);
}

td {
    padding: 15px;
    border-bottom: 1px solid #edf2f7;
    vertical-align: middle;
}

tr:last-child td {
    border-bottom: 0;
}

.actions {
    display: flex;
    gap: 10px;
    align-items: center;
    flex-wrap: wrap;
}

.actions a,
.link-button {
    color: var(--admin-primary);
    font-weight: 700;
    text-decoration: none;
    background: transparent;
    padding: 0;
}

.link-danger {
    color: var(--admin-danger);
    border: 0;
    background: transparent;
    font-weight: 700;
    cursor: pointer;
    padding: 0;
}

.badge {
    display: inline-flex;
    align-items: center;
    padding: 5px 10px;
    border-radius: 999px;
    font-size: 13px;
    font-weight: 700;
}

.badge.success {
    background: #dcfce7;
    color: #166534;
}

.badge.danger {
    background: #fee2e2;
    color: #991b1b;
}

.badge.warning {
    background: #fef3c7;
    color: #92400e;
}

.form-grid,
.form-card {
    background: white;
    border: 1px solid var(--admin-border);
    border-radius: 18px;
    box-shadow: var(--admin-shadow);
    padding: 22px;
}

.form-grid {
    display: grid;
    gap: 18px;
    max-width: 920px;
}

.form-card {
    display: grid;
    gap: 16px;
}

label {
    display: grid;
    gap: 8px;
    font-weight: 700;
    color: #334155;
}

input,
select,
textarea {
    width: 100%;
    border: 1px solid var(--admin-border);
    border-radius: 10px;
    padding: 12px 13px;
    font: inherit;
    outline: none;
    background: white;
}

input:focus,
select:focus,
textarea:focus {
    border-color: var(--admin-primary);
    box-shadow: 0 0 0 3px rgba(11, 79, 156, 0.12);
}

textarea {
    resize: vertical;
}

.check {
    display: flex;
    align-items: center;
    gap: 10px;
    font-weight: 600;
}

.check input {
    width: auto;
}

.check-list {
    display: grid;
    gap: 10px;
}

.form-actions {
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
    align-items: center;
}

.flash-wrapper {
    display: grid;
    gap: 10px;
    margin-bottom: 18px;
}

.flash-message {
    border-radius: 12px;
    padding: 13px 16px;
    font-weight: 700;
    border: 1px solid var(--admin-border);
    background: white;
}

.flash-message.success {
    background: #dcfce7;
    color: #166534;
}

.flash-message.danger,
.flash-message.error {
    background: #fee2e2;
    color: #991b1b;
}

.flash-message.warning {
    background: #fef3c7;
    color: #92400e;
}

.admin-search {
    max-width: 360px;
    margin-bottom: 16px;
}

.admin-search input {
    background: white;
}

@media (max-width: 900px) {
    .admin-sidebar {
        transform: translateX(-100%);
    }

    .admin-sidebar.open {
        transform: translateX(0);
    }

    .admin-main {
        margin-left: 0;
    }

    .sidebar-toggle {
        display: inline-grid;
        place-items: center;
    }

    .admin-content {
        padding: 20px;
    }

    .section-head.row {
        align-items: flex-start;
        flex-direction: column;
    }
}
````

## File: LMS-main/static/css/admin/asignar_alumnos.css
````css
.check-list {
    max-width: 760px;
}

.check {
    background: #f8fafc;
    border: 1px solid var(--admin-border);
    border-radius: 12px;
    padding: 12px 14px;
}

.check:hover {
    background: #eef6ff;
}
````

## File: LMS-main/static/css/admin/asignar_profesor.css
````css
.check-list {
    max-width: 720px;
}

.check {
    background: #f8fafc;
    border: 1px solid var(--admin-border);
    border-radius: 12px;
    padding: 12px 14px;
}

.check:hover {
    background: #eef6ff;
}
````

## File: LMS-main/static/css/admin/clases.css
````css
.table-wrap td:first-child {
    font-weight: 800;
    color: var(--admin-primary);
}
````

## File: LMS-main/static/css/admin/dashboard.css
````css
.stats-grid {
    display: grid;
    grid-template-columns: repeat(4, minmax(160px, 1fr));
    gap: 18px;
    margin-bottom: 28px;
}

.stat {
    background: white;
    border: 1px solid var(--admin-border);
    border-radius: 18px;
    padding: 22px;
    box-shadow: var(--admin-shadow);
    position: relative;
    overflow: hidden;
}

.stat::after {
    content: "";
    position: absolute;
    width: 90px;
    height: 90px;
    right: -30px;
    top: -30px;
    border-radius: 50%;
    background: rgba(11, 79, 156, 0.08);
}

.stat span {
    display: block;
    font-size: 34px;
    font-weight: 800;
    color: var(--admin-primary);
    margin-bottom: 8px;
}

.stat p {
    margin: 0;
    color: var(--admin-muted);
    font-weight: 700;
}

@media (max-width: 1000px) {
    .stats-grid {
        grid-template-columns: repeat(2, minmax(160px, 1fr));
    }
}

@media (max-width: 560px) {
    .stats-grid {
        grid-template-columns: 1fr;
    }
}
````

## File: LMS-main/static/css/admin/formulario_clase.css
````css
input[name="codigo_clase"] {
    text-transform: uppercase;
}

input[name="nombre_grupo"] {
    text-transform: uppercase;
}
````

## File: LMS-main/static/css/admin/formulario_materia.css
````css
textarea[name="descripcion"] {
    min-height: 130px;
}
````

## File: LMS-main/static/css/admin/formulario_usuario.css
````css
.form-grid label:has(input[name="password"]) {
    border-top: 1px solid var(--admin-border);
    padding-top: 18px;
}

.password-hint {
    color: var(--admin-muted);
    font-size: 13px;
    margin: -8px 0 0;
}
````

## File: LMS-main/static/css/admin/materias.css
````css
.table-wrap td:nth-child(3) {
    max-width: 420px;
    color: var(--admin-muted);
}
````

## File: LMS-main/static/css/admin/usuarios.css
````css
.usuario-name {
    font-weight: 800;
    color: var(--admin-text);
}

.usuario-email {
    color: var(--admin-muted);
    font-size: 14px;
}

.actions form {
    margin: 0;
}
````

## File: LMS-main/static/css/bienvenida.css
````css
:root {
    --primary: #1756b3;
    --primary-dark: #103f88;
    --primary-light: #eaf2ff;
    --professor: #147d72;
    --professor-light: #e6f6f3;
    --background: #f4f7fb;
    --surface: #ffffff;
    --text: #1c2733;
    --text-light: #647184;
    --border: #dce4ee;
    --shadow: 0 16px 45px rgba(34, 59, 89, 0.1);
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    min-height: 100vh;
    background:
        radial-gradient(
            circle at top left,
            #e9f2ff 0,
            transparent 35%
        ),
        var(--background);
    color: var(--text);
    font-family: Arial, Helvetica, sans-serif;
}

a {
    color: inherit;
    text-decoration: none;
}

.welcome-page {
    min-height: 100vh;
    padding: 40px 20px;
    display: grid;
    place-items: center;
}

.welcome-container {
    width: min(820px, 100%);
}

.welcome-header {
    margin-bottom: 38px;
    text-align: center;
}

.logo {
    width: 74px;
    height: 74px;
    margin: 0 auto 18px;
    display: grid;
    place-items: center;
    background: var(--primary);
    color: white;
    border-radius: 20px;
    box-shadow: 0 10px 25px rgba(23, 86, 179, 0.22);
    font-size: 1.15rem;
    font-weight: 700;
}

.institution {
    margin-bottom: 8px;
    color: var(--primary);
    font-size: 0.82rem;
    font-weight: 700;
    letter-spacing: 0.8px;
    text-transform: uppercase;
}

.welcome-header h1 {
    margin-bottom: 12px;
    font-size: clamp(1.9rem, 5vw, 2.8rem);
}

.description {
    color: var(--text-light);
    font-size: 1rem;
}

.user-options {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 22px;
}

.user-card {
    min-height: 190px;
    padding: 28px;
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 18px;
    box-shadow: var(--shadow);
    transition:
        transform 0.2s ease,
        border-color 0.2s ease,
        box-shadow 0.2s ease;
}

.user-card:hover {
    transform: translateY(-5px);
    border-color: var(--primary);
    box-shadow: 0 20px 50px rgba(34, 59, 89, 0.15);
}

.card-icon {
    width: 52px;
    height: 52px;
    margin-bottom: 22px;
    display: grid;
    place-items: center;
    background: var(--primary-light);
    color: var(--primary);
    border-radius: 14px;
    font-size: 1.2rem;
    font-weight: 700;
}

.professor-icon {
    background: var(--professor-light);
    color: var(--professor);
}

.user-card h2 {
    margin-bottom: 7px;
    font-size: 1.3rem;
}

.user-card p {
    padding-right: 22px;
    color: var(--text-light);
    line-height: 1.5;
}

.arrow {
    position: absolute;
    right: 25px;
    bottom: 24px;
    color: var(--primary);
    font-size: 1.5rem;
    font-weight: 700;
}

.admin-access {
    width: 44px;
    height: 44px;
    position: fixed;
    right: 22px;
    bottom: 20px;
    display: grid;
    place-items: center;
    background: #e5e9ef;
    color: #6f7986;
    border: 1px solid #d1d7df;
    border-radius: 50%;
    font-size: 1.15rem;
    opacity: 0.45;
    transition:
        opacity 0.2s ease,
        background 0.2s ease,
        transform 0.2s ease;
}

.admin-access:hover,
.admin-access:focus {
    background: white;
    opacity: 1;
    transform: rotate(30deg);
    outline: 3px solid rgba(23, 86, 179, 0.15);
}

@media (max-width: 650px) {
    .welcome-page {
        padding: 30px 18px 80px;
    }

    .user-options {
        grid-template-columns: 1fr;
    }

    .user-card {
        min-height: 170px;
    }
}
````

## File: LMS-main/static/js/admin/admin-layout.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    const sidebar = document.getElementById("adminSidebar");
    const toggle = document.getElementById("sidebarToggle");
    const links = document.querySelectorAll(".sidebar-link");
    const currentPath = window.location.pathname;

    if (toggle && sidebar) {
        toggle.addEventListener("click", function () {
            sidebar.classList.toggle("open");
        });
    }

    links.forEach(function (link) {
        const href = link.getAttribute("href");

        if (href && currentPath.startsWith(href)) {
            link.classList.add("active");
        }
    });

    document.querySelectorAll(".flash-message").forEach(function (message) {
        setTimeout(function () {
            message.style.opacity = "0";
            message.style.transform = "translateY(-8px)";

            setTimeout(function () {
                message.remove();
            }, 300);
        }, 4500);
    });
});
````

## File: LMS-main/static/js/admin/asignar_alumnos.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    if (!window.location.pathname.includes("/alumnos")) {
        return;
    }

    const list = document.querySelector(".check-list");

    if (!list) {
        return;
    }

    const toolbar = document.createElement("div");
    toolbar.className = "form-actions";
    toolbar.innerHTML = `
        <button type="button" class="button secondary" data-check-all>Seleccionar todos</button>
        <button type="button" class="button secondary" data-uncheck-all>Limpiar selección</button>
        <input type="search" placeholder="Buscar alumno..." data-filter class="admin-filter-input">
    `;

    list.before(toolbar);

    const checkAll = toolbar.querySelector("[data-check-all]");
    const uncheckAll = toolbar.querySelector("[data-uncheck-all]");
    const filter = toolbar.querySelector("[data-filter]");

    checkAll.addEventListener("click", function () {
        list.querySelectorAll("input[type='checkbox']").forEach(function (checkbox) {
            checkbox.checked = true;
        });
    });

    uncheckAll.addEventListener("click", function () {
        list.querySelectorAll("input[type='checkbox']").forEach(function (checkbox) {
            checkbox.checked = false;
        });
    });

    filter.addEventListener("input", function () {
        const value = filter.value.toLowerCase().trim();

        list.querySelectorAll(".check").forEach(function (item) {
            item.style.display = item.textContent.toLowerCase().includes(value) ? "flex" : "none";
        });
    });
});
````

## File: LMS-main/static/js/admin/asignar_profesor.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    if (!window.location.pathname.includes("/profesores")) {
        return;
    }

    const list = document.querySelector(".check-list");

    if (!list) {
        return;
    }

    const toolbar = document.createElement("div");
    toolbar.className = "form-actions";
    toolbar.innerHTML = `
        <button type="button" class="button secondary" data-check-all>Seleccionar todos</button>
        <button type="button" class="button secondary" data-uncheck-all>Limpiar selección</button>
    `;

    list.before(toolbar);

    toolbar.querySelector("[data-check-all]").addEventListener("click", function () {
        list.querySelectorAll("input[type='checkbox']").forEach(function (checkbox) {
            checkbox.checked = true;
        });
    });

    toolbar.querySelector("[data-uncheck-all]").addEventListener("click", function () {
        list.querySelectorAll("input[type='checkbox']").forEach(function (checkbox) {
            checkbox.checked = false;
        });
    });
});
````

## File: LMS-main/static/js/admin/clases.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    const table = document.querySelector(".table-wrap table");

    if (!table || !window.location.pathname.includes("/admin/clases")) {
        return;
    }

    const search = document.createElement("div");
    search.className = "admin-search";
    search.innerHTML = `
        <input type="search" placeholder="Buscar clase, materia, periodo o grupo...">
    `;

    table.closest(".table-wrap").before(search);

    const input = search.querySelector("input");
    const rows = table.querySelectorAll("tbody tr");

    input.addEventListener("input", function () {
        const value = input.value.toLowerCase().trim();

        rows.forEach(function (row) {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
});
````

## File: LMS-main/static/js/admin/dashboard.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    const stats = document.querySelectorAll(".stat span");

    stats.forEach(function (stat) {
        const finalValue = Number(stat.textContent.trim());

        if (Number.isNaN(finalValue)) {
            return;
        }

        let currentValue = 0;
        const increment = Math.max(1, Math.ceil(finalValue / 25));

        const timer = setInterval(function () {
            currentValue += increment;

            if (currentValue >= finalValue) {
                currentValue = finalValue;
                clearInterval(timer);
            }

            stat.textContent = currentValue;
        }, 20);
    });
});
````

## File: LMS-main/static/js/admin/formulario_clase.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    const form = document.querySelector("form.form-grid");

    if (!form || !window.location.pathname.includes("/admin/clases")) {
        return;
    }

    const codigo = form.querySelector("input[name='codigo_clase']");
    const grupo = form.querySelector("input[name='nombre_grupo']");
    const materia = form.querySelector("select[name='materia_id']");
    const periodo = form.querySelector("select[name='periodo_id']");

    function normalizar(value) {
        return value
            .trim()
            .toUpperCase()
            .replace(/\s+/g, "-")
            .replace(/[^A-Z0-9-]/g, "");
    }

    if (grupo) {
        grupo.addEventListener("input", function () {
            grupo.value = normalizar(grupo.value);
        });
    }

    if (codigo) {
        codigo.addEventListener("input", function () {
            codigo.value = normalizar(codigo.value);
        });
    }

    form.addEventListener("submit", function (event) {
        if (!materia.value || !periodo.value || !grupo.value.trim()) {
            event.preventDefault();
            alert("Selecciona materia, periodo y grupo.");
        }
    });
});
````

## File: LMS-main/static/js/admin/formulario_materia.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    const form = document.querySelector("form.form-grid");

    if (!form || !window.location.pathname.includes("/admin/materias")) {
        return;
    }

    const clave = form.querySelector("input[name='clave']");
    const nombre = form.querySelector("input[name='nombre']");

    if (clave) {
        clave.addEventListener("input", function () {
            clave.value = clave.value.toUpperCase().replace(/\s+/g, "-");
        });
    }

    form.addEventListener("submit", function (event) {
        if (!clave.value.trim() || !nombre.value.trim()) {
            event.preventDefault();
            alert("La clave y el nombre de la materia son obligatorios.");
        }
    });
});
````

## File: LMS-main/static/js/admin/formulario_usuario.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    const form = document.querySelector("form.form-grid");

    if (!form || !window.location.pathname.includes("/admin/usuarios")) {
        return;
    }

    const nombre = form.querySelector("input[name='nombre']");
    const paterno = form.querySelector("input[name='apellido_paterno']");
    const correo = form.querySelector("input[name='correo']");
    const password = form.querySelector("input[name='password']");

    if (password) {
        const hint = document.createElement("p");
        hint.className = "password-hint";
        hint.textContent = "Para editar un usuario, deja la contraseña vacía si no deseas cambiarla.";
        password.insertAdjacentElement("afterend", hint);
    }

    form.addEventListener("submit", function (event) {
        if (!nombre.value.trim() || !paterno.value.trim() || !correo.value.trim()) {
            event.preventDefault();
            alert("Completa los campos obligatorios.");
            return;
        }

        if (!correo.value.includes("@")) {
            event.preventDefault();
            alert("Ingresa un correo válido.");
        }
    });
});
````

## File: LMS-main/static/js/admin/materias.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    const table = document.querySelector(".table-wrap table");

    if (!table || !window.location.pathname.includes("/admin/materias")) {
        return;
    }

    const search = document.createElement("div");
    search.className = "admin-search";
    search.innerHTML = `
        <input type="search" placeholder="Buscar materia por clave o nombre...">
    `;

    table.closest(".table-wrap").before(search);

    const input = search.querySelector("input");
    const rows = table.querySelectorAll("tbody tr");

    input.addEventListener("input", function () {
        const value = input.value.toLowerCase().trim();

        rows.forEach(function (row) {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
});
````

## File: LMS-main/static/js/admin/usuarios.js
````javascript
document.addEventListener("DOMContentLoaded", function () {
    const table = document.querySelector(".table-wrap table");

    if (!table || !window.location.pathname.includes("/admin/usuarios")) {
        return;
    }

    const search = document.createElement("div");
    search.className = "admin-search";
    search.innerHTML = `
        <input type="search" placeholder="Buscar usuario, correo o identificador...">
    `;

    table.closest(".table-wrap").before(search);

    const input = search.querySelector("input");
    const rows = table.querySelectorAll("tbody tr");

    input.addEventListener("input", function () {
        const value = input.value.toLowerCase().trim();

        rows.forEach(function (row) {
            const text = row.textContent.toLowerCase();
            row.style.display = text.includes(value) ? "" : "none";
        });
    });

    document.querySelectorAll("form[onsubmit]").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const confirmed = confirm("¿Confirmas esta acción?");
            if (!confirmed) {
                event.preventDefault();
            }
        });
    });
});
````

## File: LMS-main/static/js/bienvenida.js
````javascript
document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll(".user-card").forEach((card) => {
        card.addEventListener("keyup", (event) => {
            if (event.key === "Enter") card.click();
        });
    });
});
````

## File: LMS-main/static/js/materiales.js
````javascript
document.addEventListener("DOMContentLoaded", () => {
    const alcance = document.querySelector("[name='alcance']");
    const alumnos = document.querySelector("[data-alumnos]");
    const previewButton = document.querySelector("[data-preview-button]");
    const preview = document.querySelector("[data-preview]");

    function toggleAlumnos() {
        if (!alcance || !alumnos) return;
        alumnos.hidden = alcance.value !== "INDIVIDUAL";
    }

    if (alcance) {
        alcance.addEventListener("change", toggleAlumnos);
        toggleAlumnos();
    }

    if (previewButton && preview) {
        previewButton.addEventListener("click", () => {
            const title = document.querySelector("[name='titulo']").value || "Vista previa";
            const fields = ["introduccion", "objetivo", "metodologia_trabajo", "detalles_material", "referencias_bibliograficas", "conclusion_material"];
            preview.innerHTML = `<h2>${title}</h2>` + fields.map((field) => {
                const label = document.querySelector(`[for='${field}']`).textContent;
                const value = document.querySelector(`[name='${field}']`).value || "Sin contenido";
                return `<section><h3>${label}</h3><p>${value.replaceAll("<", "&lt;")}</p></section>`;
            }).join("");
            preview.hidden = false;
        });
    }
});
````

## File: LMS-main/static/separador.txt
````

````

## File: LMS-main/templates/admin/asignar_alumnos.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Asignar alumnos | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px;max-width:900px}.check-card{border:1px solid #dce6f3;border-radius:14px;padding:14px;margin-bottom:10px;background:#f8fafc}.btn-primary{background:#0b5cad;border-color:#0b5cad}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link active" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Asignar alumnos</strong></header>

        <section class="content">
            <h1 class="fw-bold">Asignar alumnos</h1>
            <p class="text-muted">{{ clase.materia.nombre }} - {{ clase.nombre_grupo }}</p>

            <form method="post" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="mb-3 d-flex gap-2 flex-wrap">
                    <button type="button" class="btn btn-outline-primary rounded-pill" id="seleccionarTodos">Seleccionar todos</button>
                    <button type="button" class="btn btn-outline-secondary rounded-pill" id="limpiarSeleccion">Limpiar selección</button>
                    <input id="buscarAlumno" class="form-control rounded-pill" style="max-width:300px" placeholder="Buscar alumno...">
                </div>

                <div id="listaAlumnos">
                    {% for alumno in alumnos %}
                        <label class="check-card d-flex align-items-center gap-3 alumno-item">
                            <input class="form-check-input" type="checkbox" name="alumnos" value="{{ alumno.id }}" {% if alumno.id in alumnos_asignados %}checked{% endif %}>
                            <span>
                                <strong>{{ alumno.usuario.nombre_completo }}</strong><br>
                                <small class="text-muted">{{ alumno.matricula }} | {{ alumno.carrera.nombre }} | {{ alumno.cuatrimestre }}°</small>
                            </span>
                        </label>
                    {% else %}
                        <p class="text-muted">No hay alumnos activos registrados.</p>
                    {% endfor %}
                </div>

                <div class="mt-4 d-flex gap-2">
                    <button class="btn btn-primary rounded-pill px-4" type="submit">Guardar inscripciones</button>
                    <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('admin.clases') }}">Cancelar</a>
                </div>
            </form>
        </section>
    </main>
</div>

<script>
    document.getElementById("seleccionarTodos").onclick = () => document.querySelectorAll("[name='alumnos']").forEach(c => c.checked = true);
    document.getElementById("limpiarSeleccion").onclick = () => document.querySelectorAll("[name='alumnos']").forEach(c => c.checked = false);

    document.getElementById("buscarAlumno").addEventListener("input", function(){
        const value = this.value.toLowerCase();
        document.querySelectorAll(".alumno-item").forEach(item => {
            item.style.display = item.textContent.toLowerCase().includes(value) ? "flex" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/asignar_profesor.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Asignar profesores | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px;max-width:850px}.check-card{border:1px solid #dce6f3;border-radius:14px;padding:14px;margin-bottom:10px;background:#f8fafc}.btn-primary{background:#0b5cad;border-color:#0b5cad}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link active" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Asignar profesores</strong></header>

        <section class="content">
            <h1 class="fw-bold">Asignar profesores</h1>
            <p class="text-muted">{{ clase.materia.nombre }} - {{ clase.nombre_grupo }}</p>

            <form method="post" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="mb-3 d-flex gap-2 flex-wrap">
                    <button type="button" class="btn btn-outline-primary rounded-pill" id="seleccionarTodos">Seleccionar todos</button>
                    <button type="button" class="btn btn-outline-secondary rounded-pill" id="limpiarSeleccion">Limpiar selección</button>
                </div>

                {% for profesor in profesores %}
                    <label class="check-card d-flex align-items-center gap-3">
                        <input class="form-check-input" type="checkbox" name="profesores" value="{{ profesor.id }}" {% if profesor.id in profesores_asignados %}checked{% endif %}>
                        <span>
                            <strong>{{ profesor.usuario.nombre_completo }}</strong><br>
                            <small class="text-muted">{{ profesor.numero_empleado }}</small>
                        </span>
                    </label>
                {% else %}
                    <p class="text-muted">No hay profesores activos registrados.</p>
                {% endfor %}

                <div class="mt-4 d-flex gap-2">
                    <button class="btn btn-primary rounded-pill px-4" type="submit">Guardar asignación</button>
                    <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('admin.clases') }}">Cancelar</a>
                </div>
            </form>
        </section>
    </main>
</div>

<script>
    document.getElementById("seleccionarTodos").onclick = () => document.querySelectorAll("[name='profesores']").forEach(c => c.checked = true);
    document.getElementById("limpiarSeleccion").onclick = () => document.querySelectorAll("[name='profesores']").forEach(c => c.checked = false);
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/carreras.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Carreras | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.card-box{background:white;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);border:0}.btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link active" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Carreras</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold">Carreras</h1>
                    <p class="text-muted mb-0">Oferta académica de la UPQ (ingenierías y licenciaturas).</p>
                </div>

                <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('admin.formulario_carrera') }}">
                    <i class="bi bi-plus-circle me-1"></i>Nueva carrera
                </a>
            </div>

            <div class="card card-box p-4">
                <input id="buscarTabla" class="form-control rounded-pill mb-3" placeholder="Buscar carrera...">

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Clave</th>
                                <th>Nombre</th>
                                <th>Estado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody id="tablaDatos">
                            {% for carrera in carreras %}
                                <tr>
                                    <td><strong class="text-primary">{{ carrera.clave }}</strong></td>
                                    <td>{{ carrera.nombre }}</td>
                                    <td>
                                        {% if carrera.activa %}
                                            <span class="badge text-bg-success">Activa</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Inactiva</span>
                                        {% endif %}
                                    </td>
                                    <td>
                                        <a class="btn btn-sm btn-outline-primary" href="{{ url_for('admin.formulario_carrera', carrera_id=carrera.id) }}">
                                            <i class="bi bi-pencil-square"></i>
                                        </a>
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="4" class="text-center text-muted py-4">No hay carreras registradas.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.getElementById("buscarTabla").addEventListener("input", function(){
        const value = this.value.toLowerCase();
        document.querySelectorAll("#tablaDatos tr").forEach(row => {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/clases.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Clases | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.card-box{background:white;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);border:0}.btn-primary{background:#0b5cad;border-color:#0b5cad}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link active" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Clases</strong></header>

        <section class="content">
            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold">Clases</h1>
                    <p class="text-muted mb-0">Administración de clases, profesores y alumnos.</p>
                </div>

                <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('admin.formulario_clase') }}">
                    <i class="bi bi-plus-circle me-1"></i>Nueva clase
                </a>
            </div>

            <div class="card card-box p-4">
                <input id="buscarTabla" class="form-control rounded-pill mb-3" placeholder="Buscar clase...">

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Código</th>
                                <th>Materia</th>
                                <th>Periodo</th>
                                <th>Grupo</th>
                                <th>Estado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody id="tablaDatos">
                            {% for clase in clases %}
                                <tr>
                                    <td><strong class="text-primary">{{ clase.codigo_clase }}</strong></td>
                                    <td>{{ clase.materia.nombre }}</td>
                                    <td>{{ clase.periodo.nombre }}</td>
                                    <td>{{ clase.nombre_grupo }}</td>
                                    <td>
                                        {% if clase.activa %}
                                            <span class="badge text-bg-success">Activa</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Inactiva</span>
                                        {% endif %}
                                    </td>
                                    <td>
                                        <div class="d-flex gap-2 flex-wrap">
                                            <a class="btn btn-sm btn-outline-primary" href="{{ url_for('admin.formulario_clase', clase_id=clase.id) }}"><i class="bi bi-pencil-square"></i></a>
                                            <a class="btn btn-sm btn-outline-dark" href="{{ url_for('admin.unidades_clase', clase_id=clase.id) }}" title="Ver unidades y materiales"><i class="bi bi-collection"></i></a>
                                            <a class="btn btn-sm btn-outline-success" href="{{ url_for('admin.asignar_profesor', clase_id=clase.id) }}"><i class="bi bi-person-workspace"></i></a>
                                            <a class="btn btn-sm btn-outline-info" href="{{ url_for('admin.asignar_alumnos', clase_id=clase.id) }}"><i class="bi bi-people"></i></a>
                                        </div>
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="6" class="text-center text-muted py-4">No hay clases registradas.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.getElementById("buscarTabla").addEventListener("input", function(){
        const value = this.value.toLowerCase();
        document.querySelectorAll("#tablaDatos tr").forEach(row => {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/dashboard.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Administración | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}
        .sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}
        .brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .brand small{color:#d9ecff}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}
        .nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}
        .logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}
        .topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}
        .content{padding:30px}
        .stat-card{border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);position:relative;overflow:hidden}
        .stat-card:after{content:"";position:absolute;width:96px;height:96px;right:-28px;top:-28px;border-radius:50%;background:#eaf1f9}
        .stat-number{font-size:38px;font-weight:800;color:#0757a6}
        .chart-card{border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08)}
        .chart-box{height:260px;display:flex;align-items:center;justify-content:center}
        .flash-message{border-radius:14px;padding:12px 16px;margin-bottom:12px;font-weight:700}
        .success{background:#dcfce7;color:#166534}.danger,.error{background:#fee2e2;color:#991b1b}.warning{background:#fef3c7;color:#92400e}
        @media(max-width:900px){.sidebar{position:relative;width:100%;min-height:auto}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand">
            <div class="brand-icon">LMS</div>
            <div>
                <strong>UPQ</strong><br>
                <small>Administración</small>
            </div>
        </div>

        <nav>
            <a class="nav-link active" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>

        <div class="sidebar-footer">
            <p class="mb-1">{{ current_user.nombre_completo }}</p>
            <small>{{ current_user.correo }}</small><br>
            <a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}">
                <i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión
            </a>
        </div>
    </aside>

    <main class="main">
        <header class="topbar">
            <div>
                <strong>Panel administrativo</strong><br>
                <small class="text-muted">Plataforma LMS UPQ</small>
            </div>
        </header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% if messages %}
                    {% for category, message in messages %}
                        <div class="flash-message {{ category }}">{{ message }}</div>
                    {% endfor %}
                {% endif %}
            {% endwith %}

            <div class="mb-4">
                <h1 class="fw-bold">Administración</h1>
                <p class="text-muted">Resumen general de actividad académica.</p>
            </div>

            <div class="row g-4 mb-4">
                <div class="col-md-3">
                    <div class="card stat-card p-4">
                        <i class="bi bi-mortarboard fs-3 text-primary"></i>
                        <div class="stat-number">{{ stats.alumnos }}</div>
                        <strong>Alumnos activos</strong>
                    </div>
                </div>

                <div class="col-md-3">
                    <div class="card stat-card p-4">
                        <i class="bi bi-person-workspace fs-3 text-primary"></i>
                        <div class="stat-number">{{ stats.profesores }}</div>
                        <strong>Profesores activos</strong>
                    </div>
                </div>

                <div class="col-md-3">
                    <div class="card stat-card p-4">
                        <i class="bi bi-journal-bookmark fs-3 text-primary"></i>
                        <div class="stat-number">{{ stats.materias }}</div>
                        <strong>Materias activas</strong>
                    </div>
                </div>

                <div class="col-md-3">
                    <div class="card stat-card p-4">
                        <i class="bi bi-easel2 fs-3 text-primary"></i>
                        <div class="stat-number">{{ stats.clases }}</div>
                        <strong>Clases activas</strong>
                    </div>
                </div>
            </div>

            <div class="row g-4">
                <div class="col-lg-4">
                    <div class="card chart-card p-4">
                        <h5 class="fw-bold">Clases creadas este mes</h5>
                        <p class="text-muted mb-2">Meta mensual: 3 clases</p>
                        <div class="chart-box">
                            <canvas id="clasesMesChart"></canvas>
                        </div>
                        <div class="text-center fw-bold">
                            {{ stats.clases_mes }} de 3 clases
                        </div>
                    </div>
                </div>

                <div class="col-lg-4">
                    <div class="card chart-card p-4">
                        <h5 class="fw-bold">Usuarios creados este mes</h5>
                        <p class="text-muted mb-2">Meta mensual: 2 usuarios</p>
                        <div class="chart-box">
                            <canvas id="usuariosMesChart"></canvas>
                        </div>
                        <div class="text-center fw-bold">
                            {{ stats.usuarios_mes }} de 2 usuarios
                        </div>
                    </div>
                </div>

                <div class="col-lg-4">
                    <div class="card chart-card p-4">
                        <h5 class="fw-bold">Estado de clases</h5>
                        <p class="text-muted mb-2">Activas e inactivas</p>
                        <div class="chart-box">
                            <canvas id="estadoClasesChart"></canvas>
                        </div>
                        <div class="text-center fw-bold">
                            {{ stats.clases_activas }} activas / {{ stats.clases_inactivas }} inactivas
                        </div>
                    </div>
                </div>
            </div>
        </section>
    </main>
</div>

<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<script>
    const clasesMes = Number("{{ stats.clases_mes|default(0) }}");
    const usuariosMes = Number("{{ stats.usuarios_mes|default(0) }}");
    const clasesActivas = Number("{{ stats.clases_activas|default(0) }}");
    const clasesInactivas = Number("{{ stats.clases_inactivas|default(0) }}");

    function donut(id, labels, data, colors) {
        new Chart(document.getElementById(id), {
            type: "doughnut",
            data: {
                labels: labels,
                datasets: [{
                    data: data,
                    backgroundColor: colors,
                    borderWidth: 0
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: "72%",
                plugins: {
                    legend: {
                        position: "bottom"
                    }
                }
            }
        });
    }

    donut(
        "clasesMesChart",
        ["Avance", "Pendiente"],
        [Math.min(clasesMes, 3), Math.max(3 - clasesMes, 0)],
        ["#0b5cad", "#dbe7f3"]
    );

    donut(
        "usuariosMesChart",
        ["Avance", "Pendiente"],
        [Math.min(usuariosMes, 2), Math.max(2 - usuariosMes, 0)],
        ["#0f9f8f", "#dbe7f3"]
    );

    donut(
        "estadoClasesChart",
        ["Activas", "Inactivas"],
        [clasesActivas, clasesInactivas],
        ["#22c55e", "#ef4444"]
    );
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/formulario_carrera.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Carrera | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px;max-width:850px}.form-control{border-radius:12px;padding:12px}.btn-primary{background:#0b5cad;border-color:#0b5cad}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link active" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Carrera</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <h1 class="fw-bold">{{ "Editar carrera" if carrera.id else "Nueva carrera" }}</h1>
            <p class="text-muted">Registra o modifica una carrera de la oferta académica de la UPQ.</p>

            <form method="post" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="mb-3">
                    <label class="form-label fw-bold">Clave</label>
                    <input class="form-control" name="clave" value="{{ carrera.clave or '' }}" placeholder="Ejemplo: ISC" required>
                    <small class="text-muted">Se usará en mayúsculas y sin espacios.</small>
                </div>

                <div class="mb-3">
                    <label class="form-label fw-bold">Nombre</label>
                    <input class="form-control" name="nombre" value="{{ carrera.nombre or '' }}" placeholder="Ejemplo: Ingeniería en Sistemas Computacionales" required>
                </div>

                <div class="form-check form-switch mb-4">
                    <input class="form-check-input" type="checkbox" name="activa" id="activa" {% if carrera.activa or not carrera.id %}checked{% endif %}>
                    <label class="form-check-label fw-bold" for="activa">Carrera activa</label>
                </div>
                <small class="text-muted d-block mb-4">Solo las carreras activas aparecen disponibles al registrar un alumno.</small>

                <button class="btn btn-primary rounded-pill px-4" type="submit"><i class="bi bi-save me-1"></i>Guardar</button>
                <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('admin.carreras') }}">Cancelar</a>
            </form>
        </section>
    </main>
</div>

<script>
    const clave = document.querySelector("[name='clave']");
    clave.addEventListener("input", () => {
        clave.value = clave.value.toUpperCase().replace(/\s+/g, "-");
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/formulario_clase.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Clase | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px;max-width:950px}.form-control,.form-select{border-radius:12px;padding:12px}.btn-primary{background:#0b5cad;border-color:#0b5cad}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link active" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Clase</strong></header>

        <section class="content">
            <h1 class="fw-bold">Clase</h1>
            <p class="text-muted">Registra o modifica la información de la clase.</p>

            <form method="post" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="row g-3">
                    <div class="col-md-6">
                        <label class="form-label fw-bold">Materia</label>
                        <select class="form-select" name="materia_id" required>
                            <option value="">Selecciona una materia</option>
                            {% for materia in materias %}
                                <option value="{{ materia.id }}" {% if clase.materia_id == materia.id %}selected{% endif %}>{{ materia.nombre }}</option>
                            {% endfor %}
                        </select>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Periodo académico</label>
                        <select class="form-select" name="periodo_id" required>
                            <option value="">Selecciona un periodo</option>
                            {% for periodo in periodos %}
                                <option value="{{ periodo.id }}" {% if clase.periodo_id == periodo.id %}selected{% endif %}>{{ periodo.nombre }}</option>
                            {% endfor %}
                        </select>
                        <div class="form-text">
                            ¿No aparece el periodo que buscas? <a href="{{ url_for('admin.formulario_periodo') }}">Crea uno nuevo aquí</a>.
                        </div>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Código de clase</label>
                        <input class="form-control" name="codigo_clase" value="{{ clase.codigo_clase or '' }}" placeholder="Ejemplo: ISC-PW-2026">
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Grupo</label>
                        <input class="form-control" name="nombre_grupo" value="{{ clase.nombre_grupo or '' }}" required>
                    </div>

                    <div class="col-12">
                        <label class="form-label fw-bold">Descripción</label>
                        <textarea class="form-control" name="descripcion" rows="4">{{ clase.descripcion or '' }}</textarea>
                    </div>

                    <div class="col-12">
                        <div class="form-check form-switch">
                            <input class="form-check-input" name="activa" type="checkbox" id="activa" {% if clase.activa %}checked{% endif %}>
                            <label class="form-check-label fw-bold" for="activa">Clase activa</label>
                        </div>
                    </div>
                </div>

                <div class="mt-4 d-flex gap-2">
                    <button class="btn btn-primary rounded-pill px-4" type="submit"><i class="bi bi-save me-1"></i>Guardar</button>
                    <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('admin.clases') }}">Cancelar</a>
                </div>
            </form>
        </section>
    </main>
</div>

<script>
    function normalizar(value){
        return value.trim().toUpperCase().replace(/\s+/g,"-").replace(/[^A-Z0-9-]/g,"");
    }

    document.querySelector("[name='codigo_clase']").addEventListener("input", function(){
        this.value = normalizar(this.value);
    });

    document.querySelector("[name='nombre_grupo']").addEventListener("input", function(){
        this.value = normalizar(this.value);
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/formulario_materia.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Materia | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px;max-width:850px}.form-control{border-radius:12px;padding:12px}.btn-primary{background:#0b5cad;border-color:#0b5cad}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link active" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Materia</strong></header>

        <section class="content">
            <h1 class="fw-bold">Materia</h1>
            <p class="text-muted">Registra o modifica la información de la materia.</p>

            <form method="post" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="mb-3">
                    <label class="form-label fw-bold">Clave</label>
                    <input class="form-control" name="clave" value="{{ materia.clave or '' }}" placeholder="Ejemplo: ISC-PW01" required>
                </div>

                <div class="mb-3">
                    <label class="form-label fw-bold">Nombre</label>
                    <input class="form-control" name="nombre" value="{{ materia.nombre or '' }}" required>
                </div>

                <div class="mb-3">
                    <label class="form-label fw-bold">Descripción</label>
                    <textarea class="form-control" name="descripcion" rows="5">{{ materia.descripcion or '' }}</textarea>
                </div>

                <div class="form-check form-switch mb-4">
                    <input class="form-check-input" type="checkbox" name="activa" id="activa" {% if materia.activa %}checked{% endif %}>
                    <label class="form-check-label fw-bold" for="activa">Materia activa</label>
                </div>

                <button class="btn btn-primary rounded-pill px-4" type="submit"><i class="bi bi-save me-1"></i>Guardar</button>
                <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('admin.materias') }}">Cancelar</a>
            </form>
        </section>
    </main>
</div>

<script>
    const clave = document.querySelector("[name='clave']");
    clave.addEventListener("input", () => {
        clave.value = clave.value.toUpperCase().replace(/\s+/g, "-");
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/formulario_periodo.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Periodo académico | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px;max-width:750px}.form-control{border-radius:12px;padding:12px}.btn-primary{background:#0b5cad;border-color:#0b5cad}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link active" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Periodo académico</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <h1 class="fw-bold">{{ "Editar periodo" if periodo.id else "Nuevo periodo" }}</h1>
            <p class="text-muted">Los cuatrimestres se usan para agrupar las clases (ej. "Septiembre-Diciembre 2026").</p>

            <form method="post" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="row g-3">
                    <div class="col-12">
                        <label class="form-label fw-bold">Nombre del periodo</label>
                        <input class="form-control" name="nombre" value="{{ periodo.nombre or '' }}" placeholder="Ejemplo: Septiembre-Diciembre 2026" required>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Fecha de inicio</label>
                        <input class="form-control" type="date" name="fecha_inicio" value="{{ periodo.fecha_inicio.isoformat() if periodo.fecha_inicio else '' }}" required>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Fecha de fin</label>
                        <input class="form-control" type="date" name="fecha_fin" value="{{ periodo.fecha_fin.isoformat() if periodo.fecha_fin else '' }}" required>
                    </div>

                    <div class="col-12">
                        <div class="form-check form-switch">
                            <input class="form-check-input" type="checkbox" name="activo" id="activo" {% if periodo.activo or not periodo.id %}checked{% endif %}>
                            <label class="form-check-label fw-bold" for="activo">Periodo activo</label>
                        </div>
                        <small class="text-muted">Solo los periodos activos aparecen disponibles al crear una nueva clase.</small>
                    </div>
                </div>

                <div class="mt-4 d-flex gap-2">
                    <button class="btn btn-primary rounded-pill px-4" type="submit"><i class="bi bi-save me-1"></i>Guardar</button>
                    <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('admin.periodos') }}">Cancelar</a>
                </div>
            </form>
        </section>
    </main>
</div>

<script>
    document.querySelector("form").addEventListener("submit", function (event) {
        const inicio = document.querySelector("[name='fecha_inicio']").value;
        const fin = document.querySelector("[name='fecha_fin']").value;

        if (inicio && fin && fin < inicio) {
            event.preventDefault();
            alert("La fecha de fin no puede ser anterior a la fecha de inicio.");
        }
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/formulario_usuario.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Usuario | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}
        .sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px;max-width:950px}.form-control,.form-select{border-radius:12px;padding:12px}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link {% if tipo == 'alumnos' %}active{% endif %}" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link {% if tipo == 'profesores' %}active{% endif %}" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>{{ "Alumno" if tipo == "alumnos" else "Profesor" }}</strong></header>

        <section class="content">
            <div class="mb-4">
                <h1 class="fw-bold">{{ "Alumno" if tipo == "alumnos" else "Profesor" }}</h1>
                <p class="text-muted">Registra o modifica la información del usuario.</p>
            </div>

            <form method="post" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="row g-3">
                    <div class="col-md-4">
                        <label class="form-label fw-bold">Nombre</label>
                        <input class="form-control" name="nombre" value="{{ usuario.nombre or '' }}" required>
                    </div>

                    <div class="col-md-4">
                        <label class="form-label fw-bold">Apellido paterno</label>
                        <input class="form-control" name="apellido_paterno" value="{{ usuario.apellido_paterno or '' }}" required>
                    </div>

                    <div class="col-md-4">
                        <label class="form-label fw-bold">Apellido materno</label>
                        <input class="form-control" name="apellido_materno" value="{{ usuario.apellido_materno or '' }}">
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Correo</label>
                        <input class="form-control" name="correo" type="email" value="{{ usuario.correo or '' }}" required>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">{{ "Matrícula" if tipo == "alumnos" else "Número de empleado" }}</label>
                        <input class="form-control" name="identificador" value="{% if tipo == 'alumnos' %}{{ perfil.matricula or '' }}{% else %}{{ perfil.numero_empleado or '' }}{% endif %}" required>
                    </div>

                    {% if tipo == "alumnos" %}
                        <div class="col-md-8">
                            <label class="form-label fw-bold">Carrera</label>
                            <select class="form-select" name="carrera_id" required>
                                <option value="">Selecciona una carrera</option>
                                {% for carrera in carreras %}
                                    <option value="{{ carrera.id }}" {% if perfil.carrera_id == carrera.id %}selected{% endif %}>{{ carrera.nombre }}</option>
                                {% endfor %}
                            </select>
                        </div>

                        <div class="col-md-4">
                            <label class="form-label fw-bold">Cuatrimestre</label>
                            <input class="form-control" name="cuatrimestre" type="number" min="1" max="12" value="{{ perfil.cuatrimestre or '' }}" required>
                        </div>
                    {% endif %}

                    {% if tipo == "profesores" %}
                        <div class="col-md-12">
                            <label class="form-label fw-bold">Especialidad</label>
                            <input class="form-control" name="especialidad" value="{{ perfil.especialidad or '' }}">
                        </div>
                    {% endif %}

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Contraseña</label>
                        <input class="form-control" name="password" type="password" {% if not usuario.id %}required{% endif %}>
                        {% if usuario.id %}
                            <small class="text-muted">Déjala vacía si no deseas cambiarla.</small>
                        {% endif %}
                    </div>

                    <div class="col-md-6 d-flex align-items-end">
                        <div class="form-check form-switch">
                            <input class="form-check-input" name="activo" type="checkbox" id="activo" {% if usuario.activo or not usuario.id %}checked{% endif %}>
                            <label class="form-check-label fw-bold" for="activo">Usuario activo</label>
                        </div>
                    </div>
                </div>

                <div class="mt-4 d-flex gap-2 flex-wrap">
                    <button class="btn btn-primary rounded-pill px-4" type="submit">
                        <i class="bi bi-save me-1"></i>Guardar
                    </button>

                    <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('admin.usuarios', tipo=tipo) }}">
                        Cancelar
                    </a>
                </div>
            </form>
        </section>
    </main>
</div>

<script>
    document.querySelector("form").addEventListener("submit", function(e){
        const correo = document.querySelector("[name='correo']").value;
        if(!correo.includes("@")){
            e.preventDefault();
            alert("Ingresa un correo válido.");
        }
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/materiales_unidad.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Materiales de la unidad | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.card-box{background:white;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);border:0}.badge{border-radius:999px}
        .info-banner{background:#eef6ff;border:1px solid #cfe6fb;border-radius:16px;padding:14px 18px;margin-bottom:22px;display:flex;align-items:center;gap:12px}
        .info-banner i{font-size:20px;color:#0b5cad}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link active" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>{{ unidad.titulo }}</strong></header>

        <section class="content">
            <div class="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold">{{ unidad.titulo }}</h1>
                    <p class="text-muted mb-0">{{ unidad.clase.materia.nombre }} · Grupo {{ unidad.clase.nombre_grupo }} · {{ unidad.clase.periodo.nombre }}</p>
                </div>

                <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('admin.unidades_clase', clase_id=unidad.clase_id) }}">
                    <i class="bi bi-arrow-left me-1"></i>Volver a unidades
                </a>
            </div>

            <div class="info-banner">
                <i class="bi bi-info-circle"></i>
                <div>
                    Vista de solo lectura. Los materiales solo pueden editarse desde la cuenta del profesor que los creó.
                </div>
            </div>

            <div class="card card-box p-4">
                <h4 class="fw-bold mb-3">Materiales de esta unidad</h4>

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Título</th>
                                <th>Creado por</th>
                                <th>Estado</th>
                                <th>Alcance</th>
                                <th>Compartido con</th>
                                <th>Actualizado</th>
                            </tr>
                        </thead>

                        <tbody>
                            {% for material in unidad.materiales %}
                                <tr>
                                    <td><strong>{{ material.titulo }}</strong></td>
                                    <td>{{ material.profesor.usuario.nombre_completo }}</td>
                                    <td>
                                        {% if material.estado == "PUBLICADO" %}
                                            <span class="badge text-bg-success">Publicado</span>
                                        {% elif material.estado == "BORRADOR" %}
                                            <span class="badge text-bg-warning">Borrador</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Archivado</span>
                                        {% endif %}
                                    </td>
                                    <td>{{ "Toda la clase" if material.alcance == "TODA_LA_CLASE" else "Alumnos seleccionados" }}</td>
                                    <td>
                                        {% if material.colaboradores %}
                                            {% for colaborador in material.colaboradores %}
                                                <span class="badge text-bg-info">{{ colaborador.profesor.usuario.nombre_completo }}</span>
                                            {% endfor %}
                                        {% else %}
                                            <span class="text-muted">Sin compartir</span>
                                        {% endif %}
                                    </td>
                                    <td>{{ material.actualizado_en.strftime('%d/%m/%Y %H:%M') if material.actualizado_en else "-" }}</td>
                                </tr>
                            {% else %}
                                <tr><td colspan="6" class="text-center text-muted py-4">Esta unidad todavía no tiene materiales.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>
</body>
</html>
````

## File: LMS-main/templates/admin/materias.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Materias | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.card-box{background:white;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);border:0}.btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link active" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Materias</strong></header>

        <section class="content">
            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold">Materias</h1>
                    <p class="text-muted mb-0">Catálogo de materias registradas.</p>
                </div>

                <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('admin.formulario_materia') }}">
                    <i class="bi bi-plus-circle me-1"></i>Nueva materia
                </a>
            </div>

            <div class="card card-box p-4">
                <input id="buscarTabla" class="form-control rounded-pill mb-3" placeholder="Buscar materia...">

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Clave</th>
                                <th>Nombre</th>
                                <th>Descripción</th>
                                <th>Estado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody id="tablaDatos">
                            {% for materia in materias %}
                                <tr>
                                    <td><strong class="text-primary">{{ materia.clave }}</strong></td>
                                    <td>{{ materia.nombre }}</td>
                                    <td>{{ materia.descripcion or "Sin descripción" }}</td>
                                    <td>
                                        {% if materia.activa %}
                                            <span class="badge text-bg-success">Activa</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Inactiva</span>
                                        {% endif %}
                                    </td>
                                    <td>
                                        <a class="btn btn-sm btn-outline-primary" href="{{ url_for('admin.formulario_materia', materia_id=materia.id) }}">
                                            <i class="bi bi-pencil-square"></i>
                                        </a>
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="5" class="text-center text-muted py-4">No hay materias registradas.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.getElementById("buscarTabla").addEventListener("input", function(){
        const value = this.value.toLowerCase();
        document.querySelectorAll("#tablaDatos tr").forEach(row => {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/periodos.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Periodos académicos | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.card-box{background:white;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);border:0}.btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}@media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link active" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Periodos académicos</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold">Periodos académicos</h1>
                    <p class="text-muted mb-0">Cuatrimestres en los que se organizan las clases (ej. Septiembre-Diciembre 2026).</p>
                </div>

                <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('admin.formulario_periodo') }}">
                    <i class="bi bi-plus-circle me-1"></i>Nuevo periodo
                </a>
            </div>

            <div class="card card-box p-4">
                <input id="buscarTabla" class="form-control rounded-pill mb-3" placeholder="Buscar periodo...">

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Nombre</th>
                                <th>Fecha de inicio</th>
                                <th>Fecha de fin</th>
                                <th>Estado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody id="tablaDatos">
                            {% for periodo in periodos %}
                                <tr>
                                    <td><strong class="text-primary">{{ periodo.nombre }}</strong></td>
                                    <td>{{ periodo.fecha_inicio.strftime('%d/%m/%Y') }}</td>
                                    <td>{{ periodo.fecha_fin.strftime('%d/%m/%Y') }}</td>
                                    <td>
                                        {% if periodo.activo %}
                                            <span class="badge text-bg-success">Activo</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Inactivo</span>
                                        {% endif %}
                                    </td>
                                    <td>
                                        <a class="btn btn-sm btn-outline-primary" href="{{ url_for('admin.formulario_periodo', periodo_id=periodo.id) }}">
                                            <i class="bi bi-pencil-square"></i>
                                        </a>
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="5" class="text-center text-muted py-4">No hay periodos académicos registrados.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.getElementById("buscarTabla").addEventListener("input", function(){
        const value = this.value.toLowerCase();
        document.querySelectorAll("#tablaDatos tr").forEach(row => {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/admin/unidades_clase.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Unidades | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}.layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}.brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}.nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}.sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}.main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}.card-box{background:white;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);border:0}.btn-primary{background:#0b5cad;border-color:#0b5cad}.badge{border-radius:999px}
        .info-banner{background:#eef6ff;border:1px solid #cfe6fb;border-radius:16px;padding:14px 18px;margin-bottom:22px;display:flex;align-items:center;gap:12px}
        .info-banner i{font-size:20px;color:#0b5cad}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link active" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Unidades</strong></header>

        <section class="content">
            <div class="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold">{{ clase.materia.nombre }}</h1>
                    <p class="text-muted mb-0">{{ clase.codigo_clase }} · Grupo {{ clase.nombre_grupo }} · {{ clase.periodo.nombre }}</p>
                </div>

                <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('admin.clases') }}">
                    <i class="bi bi-arrow-left me-1"></i>Volver a clases
                </a>
            </div>

            <div class="info-banner">
                <i class="bi bi-info-circle"></i>
                <div>
                    Vista de solo lectura. La creación y edición de unidades y materiales es exclusiva del profesor que imparte la clase.
                </div>
            </div>

            <div class="card card-box p-4">
                <h4 class="fw-bold mb-3">Unidades registradas</h4>

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Orden</th>
                                <th>Título</th>
                                <th>Materiales</th>
                                <th>Estado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody>
                            {% for unidad in unidades %}
                                <tr>
                                    <td>{{ unidad.orden }}</td>
                                    <td><strong>{{ unidad.titulo }}</strong></td>
                                    <td>{{ unidad.materiales|length }}</td>
                                    <td>
                                        {% if unidad.activa %}
                                            <span class="badge text-bg-success">Activa</span>
                                        {% else %}
                                            <span class="badge text-bg-secondary">Inactiva</span>
                                        {% endif %}
                                    </td>
                                    <td>
                                        <a class="btn btn-sm btn-outline-primary" href="{{ url_for('admin.materiales_unidad', unidad_id=unidad.id) }}">
                                            <i class="bi bi-eye me-1"></i>Ver materiales
                                        </a>
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="5" class="text-center text-muted py-4">Esta clase todavía no tiene unidades.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>
</body>
</html>
````

## File: LMS-main/templates/admin/usuarios.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>{{ "Alumnos" if tipo == "alumnos" else "Profesores" }} | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;gap:12px;align-items:center;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .card-box{background:white;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);border:0}.table th{background:#f8fafc}.badge{border-radius:999px}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        .flash-message{border-radius:14px;padding:12px 16px;margin-bottom:12px;font-weight:700}.success{background:#dcfce7;color:#166534}.danger,.error{background:#fee2e2;color:#991b1b}.warning{background:#fef3c7;color:#92400e}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon">LMS</div><div><strong>UPQ</strong><br><small>Administración</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('admin.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link {% if tipo == 'alumnos' %}active{% endif %}" href="{{ url_for('admin.usuarios', tipo='alumnos') }}"><i class="bi bi-mortarboard me-2"></i>Alumnos</a>
            <a class="nav-link {% if tipo == 'profesores' %}active{% endif %}" href="{{ url_for('admin.usuarios', tipo='profesores') }}"><i class="bi bi-person-workspace me-2"></i>Profesores</a>
            <a class="nav-link" href="{{ url_for('admin.materias') }}"><i class="bi bi-journal-bookmark me-2"></i>Materias</a>
            <a class="nav-link" href="{{ url_for('admin.carreras') }}"><i class="bi bi-mortarboard-fill me-2"></i>Carreras</a>
            <a class="nav-link" href="{{ url_for('admin.periodos') }}"><i class="bi bi-calendar3 me-2"></i>Periodos</a>
            <a class="nav-link" href="{{ url_for('admin.clases') }}"><i class="bi bi-easel2 me-2"></i>Clases</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><div><strong>Panel administrativo</strong><br><small class="text-muted">Gestión de usuarios</small></div></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="flash-message {{ category }}">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold mb-1">{{ "Alumnos" if tipo == "alumnos" else "Profesores" }}</h1>
                    <p class="text-muted mb-0">Gestión de usuarios sin eliminación física.</p>
                </div>

                <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('admin.crear_usuario', tipo=tipo) }}">
                    <i class="bi bi-plus-circle me-1"></i>Nuevo
                </a>
            </div>

            <div class="card card-box p-4">
                <div class="mb-3">
                    <input id="buscarTabla" class="form-control rounded-pill" placeholder="Buscar por nombre, correo o identificador...">
                </div>

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Nombre</th>
                                <th>Correo</th>
                                <th>Identificador</th>
                                {% if tipo == "alumnos" %}
                                    <th>Carrera</th>
                                    <th>Cuatrimestre</th>
                                {% else %}
                                    <th>Especialidad</th>
                                {% endif %}
                                <th>Estado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody id="tablaDatos">
                            {% for usuario in usuarios %}
                                <tr>
                                    <td><strong>{{ usuario.nombre_completo }}</strong></td>
                                    <td>{{ usuario.correo }}</td>
                                    <td>
                                        {% if tipo == "alumnos" and usuario.alumno %}
                                            {{ usuario.alumno.matricula }}
                                        {% elif usuario.profesor %}
                                            {{ usuario.profesor.numero_empleado }}
                                        {% else %}
                                            -
                                        {% endif %}
                                    </td>

                                    {% if tipo == "alumnos" %}
                                        <td>{{ usuario.alumno.carrera.nombre if usuario.alumno and usuario.alumno.carrera else "-" }}</td>
                                        <td>{{ usuario.alumno.cuatrimestre if usuario.alumno else "-" }}</td>
                                    {% else %}
                                        <td>{{ usuario.profesor.especialidad if usuario.profesor and usuario.profesor.especialidad else "-" }}</td>
                                    {% endif %}

                                    <td>
                                        {% if usuario.activo %}
                                            <span class="badge text-bg-success">Activo</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Inactivo</span>
                                        {% endif %}
                                    </td>

                                    <td>
                                        <div class="d-flex gap-2 flex-wrap">
                                            <a class="btn btn-sm btn-outline-primary" href="{{ url_for('admin.editar_usuario', tipo=tipo, usuario_id=usuario.id) }}">
                                                <i class="bi bi-pencil-square"></i>
                                            </a>

                                            {% if usuario.activo %}
                                                <form method="post" action="{{ url_for('admin.desactivar_usuario', tipo=tipo, usuario_id=usuario.id) }}" onsubmit="return confirm('¿Deseas desactivar este usuario?')">
                                                    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                                                    <button class="btn btn-sm btn-outline-danger" type="submit">
                                                        <i class="bi bi-person-x"></i>
                                                    </button>
                                                </form>
                                            {% endif %}
                                        </div>
                                    </td>
                                </tr>
                            {% else %}
                                <tr>
                                    <td colspan="{% if tipo == 'alumnos' %}7{% else %}6{% endif %}" class="text-center text-muted py-4">
                                        No hay registros.
                                    </td>
                                </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.getElementById("buscarTabla").addEventListener("input", function () {
        const value = this.value.toLowerCase();
        document.querySelectorAll("#tablaDatos tr").forEach(row => {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/alumno/clases.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Mis clases | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        :root{--azul:#0b5cad;--azul2:#063c78;--fondo:#f4f7fb;--texto:#172033;--borde:#dce6f3;--sombra:0 12px 30px rgba(15,23,42,.08)}
        *{box-sizing:border-box}
        body{background:var(--fondo);font-family:Arial,Helvetica,sans-serif;color:var(--texto);margin:0}
        .layout{display:flex;min-height:100vh}
        .sidebar{width:280px;background:linear-gradient(180deg,var(--azul2),var(--azul));color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}
        .brand-icon{width:48px;height:48px;background:white;color:var(--azul);border-radius:14px;display:grid;place-items:center;font-size:22px;flex-shrink:0}
        .brand strong,.brand small{color:white;display:block}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:700}
        .nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:white}
        .sidebar-footer p,.sidebar-footer small{color:white}
        .logout{color:white;text-decoration:none;font-weight:800}
        .main{margin-left:280px;width:calc(100% - 280px)}
        .topbar{height:72px;background:white;border-bottom:1px solid var(--borde);display:flex;align-items:center;padding:0 28px}
        .content{padding:30px}
        .card-box{background:white;border:0;border-radius:22px;box-shadow:var(--sombra)}
        .class-card{border:1px solid var(--borde);border-radius:20px;padding:22px;height:100%;background:white;box-shadow:var(--sombra);transition:.25s}
        .class-card:hover{transform:translateY(-4px);box-shadow:0 18px 40px rgba(15,23,42,.12)}
        .class-icon{width:54px;height:54px;border-radius:16px;display:grid;place-items:center;background:#eef6ff;color:var(--azul);font-size:26px;flex-shrink:0}
        .btn-primary{background:var(--azul);border-color:var(--azul)}
        .btn-primary:hover{background:var(--azul2);border-color:var(--azul2)}
        .badge{border-radius:999px}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}.content{padding:20px}}
    </style>
</head>

<body>
<div class="layout">

    <aside class="sidebar">
        <div class="brand">
            <div class="brand-icon">
                <i class="bi bi-mortarboard-fill"></i>
            </div>
            <div>
                <strong>LMS UPQ</strong>
                <small>Alumno</small>
            </div>
        </div>

        <nav>
            <a class="nav-link" href="{{ url_for('alumno.dashboard') }}">
                <i class="bi bi-speedometer2 me-2"></i>Dashboard
            </a>
            <a class="nav-link active" href="{{ url_for('alumno.clases') }}">
                <i class="bi bi-easel2 me-2"></i>Mis clases
            </a>
        </nav>

        <div class="sidebar-footer">
            <p class="mb-1">{{ current_user.nombre_completo }}</p>
            <small>{{ current_user.correo }}</small><br>
            <a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}">
                <i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión
            </a>
        </div>
    </aside>

    <main class="main">
        <header class="topbar">
            <strong>Mis clases</strong>
        </header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">
                        {{ message }}
                    </div>
                {% endfor %}
            {% endwith %}

            <div class="mb-4">
                <h1 class="fw-bold">Mis clases</h1>
                <p class="text-muted mb-0">Consulta las clases en las que estás inscrito y accede a tus materiales.</p>
            </div>

            <div class="card card-box p-4 mb-4">
                <input id="buscarClase" class="form-control rounded-pill" placeholder="Buscar por materia, grupo, periodo o código...">
            </div>

            <div class="row g-4" id="listaClases">
                {% for inscripcion in inscripciones %}
                    <div class="col-md-6 col-xl-4 clase-item">
                        <article class="class-card">
                            <div class="d-flex gap-3 mb-3">
                                <div class="class-icon">
                                    <i class="bi bi-easel2"></i>
                                </div>

                                <div>
                                    <h5 class="fw-bold mb-1">{{ inscripcion.clase.materia.nombre }}</h5>
                                    <p class="text-muted mb-0">{{ inscripcion.clase.codigo_clase }}</p>
                                </div>
                            </div>

                            <p class="mb-2">
                                <strong>Grupo:</strong> {{ inscripcion.clase.nombre_grupo }}
                            </p>

                            <p class="mb-2">
                                <strong>Periodo:</strong> {{ inscripcion.clase.periodo.nombre }}
                            </p>

                            <p class="mb-3">
                                <strong>Estado:</strong>
                                <span class="badge text-bg-success">Activo</span>
                            </p>

                            {% if inscripcion.clase.descripcion %}
                                <p class="text-muted">{{ inscripcion.clase.descripcion }}</p>
                            {% endif %}

                            <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('alumno.detalle_clase', clase_id=inscripcion.clase.id) }}">
                                <i class="bi bi-eye me-1"></i>Ver clase
                            </a>
                        </article>
                    </div>
                {% else %}
                    <div class="col-12">
                        <div class="card card-box p-5 text-center">
                            <i class="bi bi-info-circle fs-1 text-primary mb-3"></i>
                            <h4 class="fw-bold">No tienes clases asignadas</h4>
                            <p class="text-muted mb-0">Cuando el administrador te inscriba a una clase, aparecerá aquí.</p>
                        </div>
                    </div>
                {% endfor %}
            </div>
        </section>
    </main>
</div>

<script>
    const buscarClase = document.getElementById("buscarClase");

    buscarClase.addEventListener("input", function () {
        const value = this.value.toLowerCase();

        document.querySelectorAll(".clase-item").forEach(function (item) {
            item.style.display = item.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/alumno/dashboard.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Alumno | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        :root{--azul:#0b5cad;--azul2:#063c78;--fondo:#f4f7fb;--texto:#172033;--borde:#dce6f3;--sombra:0 12px 30px rgba(15,23,42,.08)}
        *{box-sizing:border-box}
        body{background:var(--fondo);font-family:Arial,Helvetica,sans-serif;color:var(--texto);margin:0}
        .layout{display:flex;min-height:100vh}
        .sidebar{width:280px;background:linear-gradient(180deg,var(--azul2),var(--azul));color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}
        .brand-icon{width:48px;height:48px;background:white;color:var(--azul);border-radius:14px;display:grid;place-items:center;font-size:22px;flex-shrink:0}
        .brand strong,.brand small{color:white;display:block}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:700}
        .nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:white}
        .sidebar-footer p,.sidebar-footer small{color:white}
        .logout{color:white;text-decoration:none;font-weight:800}
        .main{margin-left:280px;width:calc(100% - 280px)}
        .topbar{height:72px;background:white;border-bottom:1px solid var(--borde);display:flex;align-items:center;padding:0 28px}
        .content{padding:30px}
        .stat-card,.card-box{background:white;border:0;border-radius:22px;box-shadow:var(--sombra)}
        .stat-card{position:relative;overflow:hidden}
        .stat-card:after{content:"";position:absolute;width:96px;height:96px;right:-28px;top:-28px;border-radius:50%;background:#eaf1f9}
        .stat-number{font-size:38px;font-weight:800;color:var(--azul)}
        .btn-primary{background:var(--azul);border-color:var(--azul)}
        .btn-primary:hover{background:var(--azul2);border-color:var(--azul2)}
        .badge{border-radius:999px}
        .table th{background:#f8fafc}
        .material-card{border:1px solid var(--borde);border-radius:18px;padding:18px;background:#f8fafc;height:100%;transition:.25s}
        .material-card:hover{transform:translateY(-3px);box-shadow:0 14px 28px rgba(15,23,42,.08);background:white}
        .portada-thumb{width:100%;height:140px;object-fit:cover;border-radius:12px;margin-bottom:12px;background:#f0f4fa;transition:transform .2s ease}
        .portada-thumb-link:hover .portada-thumb{transform:scale(1.02);box-shadow:0 4px 12px rgba(0,0,0,.15)}
        .flash-message{border-radius:14px;padding:12px 16px;margin-bottom:12px;font-weight:700}
        .success{background:#dcfce7;color:#166534}.danger,.error{background:#fee2e2;color:#991b1b}.warning{background:#fef3c7;color:#92400e}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}.content{padding:20px}}
    </style>
</head>

<body>
<div class="layout">

    <aside class="sidebar">
        <div class="brand">
            <div class="brand-icon">
                <i class="bi bi-mortarboard-fill"></i>
            </div>
            <div>
                <strong>LMS UPQ</strong>
                <small>Alumno</small>
            </div>
        </div>

        <nav>
            <a class="nav-link active" href="{{ url_for('alumno.dashboard') }}">
                <i class="bi bi-speedometer2 me-2"></i>Dashboard
            </a>
            <a class="nav-link" href="{{ url_for('alumno.clases') }}">
                <i class="bi bi-easel2 me-2"></i>Mis clases
            </a>
        </nav>

        <div class="sidebar-footer">
            <p class="mb-1">{{ current_user.nombre_completo }}</p>
            <small>{{ current_user.correo }}</small><br>
            <a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}">
                <i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión
            </a>
        </div>
    </aside>

    <main class="main">
        <header class="topbar">
            <div>
                <strong>Panel del alumno</strong><br>
                <small class="text-muted">Plataforma LMS UPQ</small>
            </div>
        </header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="flash-message {{ category }}">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold mb-1">Bienvenido, {{ current_user.nombre }}</h1>
                    <p class="text-muted mb-0">Consulta tus clases y materiales educativos publicados.</p>
                </div>

                <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('alumno.clases') }}">
                    <i class="bi bi-easel2 me-1"></i>Ver mis clases
                </a>
            </div>

            <div class="row g-4 mb-4">
                <div class="col-md-4">
                    <div class="card stat-card p-4">
                        <i class="bi bi-easel2 fs-3 text-primary"></i>
                        <div class="stat-number">{{ inscripciones|length }}</div>
                        <strong>Clases inscritas</strong>
                    </div>
                </div>

                <div class="col-md-4">
                    <div class="card stat-card p-4">
                        <i class="bi bi-journal-richtext fs-3 text-primary"></i>
                        <div class="stat-number">{{ materiales|length }}</div>
                        <strong>Materiales disponibles</strong>
                    </div>
                </div>

                <div class="col-md-4">
                    <div class="card stat-card p-4">
                        <i class="bi bi-check-circle fs-3 text-primary"></i>
                        <div class="stat-number">{{ consultas|length }}</div>
                        <strong>Consultas registradas</strong>
                    </div>
                </div>
            </div>

            <div class="card card-box p-4 mb-4">
                <h4 class="fw-bold mb-1">Mis clases</h4>
                <p class="text-muted">Clases activas donde estás inscrito.</p>

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Código</th>
                                <th>Materia</th>
                                <th>Periodo</th>
                                <th>Grupo</th>
                                <th>Estado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody>
                            {% for inscripcion in inscripciones %}
                                <tr>
                                    <td><strong class="text-primary">{{ inscripcion.clase.codigo_clase }}</strong></td>
                                    <td>{{ inscripcion.clase.materia.nombre }}</td>
                                    <td>{{ inscripcion.clase.periodo.nombre }}</td>
                                    <td>{{ inscripcion.clase.nombre_grupo }}</td>
                                    <td><span class="badge text-bg-success">Activa</span></td>
                                    <td>
                                        <a class="btn btn-sm btn-outline-primary" href="{{ url_for('alumno.detalle_clase', clase_id=inscripcion.clase.id) }}">
                                            <i class="bi bi-eye me-1"></i>Ver
                                        </a>
                                    </td>
                                </tr>
                            {% else %}
                                <tr>
                                    <td colspan="6" class="text-center text-muted py-4">
                                        No tienes clases asignadas.
                                    </td>
                                </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>

            <div class="card card-box p-4">
                <h4 class="fw-bold mb-1">Materiales recientes</h4>
                <p class="text-muted">Últimos materiales publicados para ti.</p>

                <div class="row g-3">
                    {% for material in materiales %}
                        <div class="col-md-6 col-xl-4">
                            <article class="material-card">
                                <!-- Portada en miniatura clickeable -->
                                {% if material.portada_ruta %}
                                    <a href="{{ url_for('alumno.ver_portada', material_id=material.id) }}"
                                       target="_blank"
                                       class="portada-thumb-link"
                                       title="Ver portada completa">
                                        <img src="{{ url_for('alumno.ver_portada', material_id=material.id) }}"
                                             alt="Portada: {{ material.titulo }}"
                                             class="portada-thumb">
                                    </a>
                                {% else %}
                                    <div class="portada-thumb d-flex align-items-center justify-content-center text-muted bg-light">
                                        <i class="bi bi-image fs-1"></i>
                                    </div>
                                {% endif %}

                                <div class="d-flex align-items-start gap-3">
                                    <div class="fs-3 text-primary">
                                        <i class="bi bi-journal-richtext"></i>
                                    </div>

                                    <div>
                                        <h5 class="fw-bold mb-1">{{ material.titulo }}</h5>

                                        <p class="text-muted mb-2">
                                            {{ material.clase.materia.nombre }} · {{ material.clase.nombre_grupo }}
                                        </p>

                                        {% if material.descripcion_corta %}
                                            <p class="mb-3">{{ material.descripcion_corta }}</p>
                                        {% endif %}

                                        <div class="d-flex gap-2 flex-wrap">
                                            {% if material.portada_ruta %}
                                                <a href="{{ url_for('alumno.ver_portada', material_id=material.id) }}"
                                                   target="_blank"
                                                   class="btn btn-sm btn-outline-info rounded-pill">
                                                    <i class="bi bi-image me-1"></i>Portada
                                                </a>
                                            {% endif %}
                                            <a class="btn btn-sm btn-primary rounded-pill px-3" href="{{ url_for('alumno.material', material_id=material.id) }}">
                                                Abrir material
                                            </a>
                                        </div>
                                    </div>
                                </div>
                            </article>
                        </div>
                    {% else %}
                        <div class="col-12">
                            <p class="text-muted mb-0">No hay materiales publicados por ahora.</p>
                        </div>
                    {% endfor %}
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.querySelectorAll(".stat-number").forEach((item) => {
        const finalValue = Number(item.textContent.trim());
        if (Number.isNaN(finalValue)) return;

        let value = 0;
        const step = Math.max(1, Math.ceil(finalValue / 25));

        const timer = setInterval(() => {
            value += step;
            if (value >= finalValue) {
                value = finalValue;
                clearInterval(timer);
            }
            item.textContent = value;
        }, 18);
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/alumno/detalle_clase.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>{{ clase.materia.nombre }} | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        :root{--azul:#0b5cad;--azul2:#063c78;--fondo:#f4f7fb;--texto:#172033;--borde:#dce6f3;--sombra:0 12px 30px rgba(15,23,42,.08)}
        *{box-sizing:border-box}
        body{background:var(--fondo);font-family:Arial,Helvetica,sans-serif;color:var(--texto);margin:0}
        .layout{display:flex;min-height:100vh}
        .sidebar{width:280px;background:linear-gradient(180deg,var(--azul2),var(--azul));color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}
        .brand-icon{width:48px;height:48px;background:white;color:var(--azul);border-radius:14px;display:grid;place-items:center;font-size:22px;flex-shrink:0}
        .brand strong,.brand small{color:white;display:block}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:700}
        .nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:white}
        .sidebar-footer p,.sidebar-footer small{color:white}
        .logout{color:white;text-decoration:none;font-weight:800}
        .main{margin-left:280px;width:calc(100% - 280px)}
        .topbar{height:72px;background:white;border-bottom:1px solid var(--borde);display:flex;align-items:center;padding:0 28px}
        .content{padding:30px}
        .card-box{background:white;border:0;border-radius:22px;box-shadow:var(--sombra)}
        .unidad-section{margin-bottom:26px}
        .unidad-header{display:flex;align-items:center;gap:12px;margin-bottom:14px}
        .unidad-icon{width:42px;height:42px;border-radius:12px;background:#eef6ff;color:var(--azul);display:grid;place-items:center;font-size:20px;flex-shrink:0}
        .material-card{border:1px solid var(--borde);border-radius:20px;background:white;box-shadow:var(--sombra);padding:22px;height:100%;transition:.25s}
        .material-card:hover{transform:translateY(-4px);box-shadow:0 18px 40px rgba(15,23,42,.12)}
        .material-icon{width:54px;height:54px;border-radius:16px;display:grid;place-items:center;background:#eef6ff;color:var(--azul);font-size:26px;flex-shrink:0}
        .portada-thumb{width:100%;height:140px;object-fit:cover;border-radius:12px;margin-bottom:12px;background:#f0f4fa;transition:transform .2s ease}
        .portada-thumb-link:hover .portada-thumb{transform:scale(1.02);box-shadow:0 4px 12px rgba(0,0,0,.15)}
        .btn-primary{background:var(--azul);border-color:var(--azul)}
        .btn-primary:hover{background:var(--azul2);border-color:var(--azul2)}
        .badge{border-radius:999px}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}.content{padding:20px}}
    </style>
</head>

<body>
<div class="layout">

    <aside class="sidebar">
        <div class="brand">
            <div class="brand-icon">
                <i class="bi bi-mortarboard-fill"></i>
            </div>
            <div>
                <strong>LMS UPQ</strong>
                <small>Alumno</small>
            </div>
        </div>

        <nav>
            <a class="nav-link" href="{{ url_for('alumno.dashboard') }}">
                <i class="bi bi-speedometer2 me-2"></i>Dashboard
            </a>
            <a class="nav-link active" href="{{ url_for('alumno.clases') }}">
                <i class="bi bi-easel2 me-2"></i>Mis clases
            </a>
        </nav>

        <div class="sidebar-footer">
            <p class="mb-1">{{ current_user.nombre_completo }}</p>
            <small>{{ current_user.correo }}</small><br>
            <a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}">
                <i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión
            </a>
        </div>
    </aside>

    <main class="main">
        <header class="topbar">
            <strong>{{ clase.materia.nombre }}</strong>
        </header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">
                        {{ message }}
                    </div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold mb-1">{{ clase.materia.nombre }}</h1>
                    <p class="text-muted mb-0">
                        {{ clase.codigo_clase }} · Grupo {{ clase.nombre_grupo }} · {{ clase.periodo.nombre }}
                    </p>
                </div>

                <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('alumno.clases') }}">
                    <i class="bi bi-arrow-left me-1"></i>Volver
                </a>
            </div>

            <div class="card card-box p-4 mb-4">
                <div class="row g-3">
                    <div class="col-md-3">
                        <strong>Código</strong>
                        <p class="text-muted mb-0">{{ clase.codigo_clase }}</p>
                    </div>

                    <div class="col-md-3">
                        <strong>Grupo</strong>
                        <p class="text-muted mb-0">{{ clase.nombre_grupo }}</p>
                    </div>

                    <div class="col-md-3">
                        <strong>Periodo</strong>
                        <p class="text-muted mb-0">{{ clase.periodo.nombre }}</p>
                    </div>

                    <div class="col-md-3">
                        <strong>Estado</strong>
                        <p class="mb-0">
                            <span class="badge text-bg-success">Activa</span>
                        </p>
                    </div>

                    {% if clase.descripcion %}
                        <div class="col-12">
                            <hr>
                            <strong>Descripción</strong>
                            <p class="text-muted mb-0">{{ clase.descripcion }}</p>
                        </div>
                    {% endif %}
                </div>
            </div>

            <div class="card card-box p-4 mb-4">
                <input id="buscarMaterial" class="form-control rounded-pill" placeholder="Buscar material por título, unidad o descripción...">
            </div>

            <div id="listaUnidades">
                {% for unidad, materiales in unidades_materiales %}
                    <section class="unidad-section unidad-item">
                        <div class="unidad-header">
                            <div class="unidad-icon">
                                <i class="bi bi-collection"></i>
                            </div>
                            <div>
                                <h4 class="fw-bold mb-0">{{ unidad.titulo }}</h4>
                                {% if unidad.descripcion %}
                                    <p class="text-muted mb-0">{{ unidad.descripcion }}</p>
                                {% endif %}
                            </div>
                        </div>

                        <div class="row g-4">
                            {% for material in materiales %}
                                <div class="col-md-6 col-xl-4 material-item">
                                    <article class="material-card">
                                        <!-- Portada en miniatura clickeable -->
                                        {% if material.portada_ruta %}
                                            <a href="{{ url_for('alumno.ver_portada', material_id=material.id) }}"
                                               target="_blank"
                                               class="portada-thumb-link"
                                               title="Ver portada completa">
                                                <img src="{{ url_for('alumno.ver_portada', material_id=material.id) }}"
                                                     alt="Portada: {{ material.titulo }}"
                                                     class="portada-thumb">
                                            </a>
                                        {% else %}
                                            <div class="portada-thumb d-flex align-items-center justify-content-center text-muted bg-light">
                                                <i class="bi bi-image fs-1"></i>
                                            </div>
                                        {% endif %}

                                        <div class="d-flex gap-3 mb-3">
                                            <div class="material-icon">
                                                <i class="bi bi-journal-richtext"></i>
                                            </div>

                                            <div>
                                                <h5 class="fw-bold mb-1">{{ material.titulo }}</h5>

                                                <p class="text-muted mb-0">
                                                    {% if material.fecha_publicacion %}
                                                        Publicado: {{ material.fecha_publicacion.strftime('%d/%m/%Y') }}
                                                    {% else %}
                                                        Material publicado
                                                    {% endif %}
                                                </p>
                                            </div>
                                        </div>

                                        {% if material.descripcion_corta %}
                                            <p class="text-muted">{{ material.descripcion_corta }}</p>
                                        {% endif %}

                                        <div class="d-flex gap-2 flex-wrap mb-3">
                                            {% if material.permite_descarga %}
                                                <span class="badge text-bg-success">Descarga permitida</span>
                                            {% else %}
                                                <span class="badge text-bg-secondary">Solo consulta</span>
                                            {% endif %}

                                            <span class="badge text-bg-primary">
                                                {{ material.recursos|length }} recursos
                                            </span>
                                        </div>

                                        <div class="d-flex gap-2 flex-wrap">
                                            {% if material.portada_ruta %}
                                                <a href="{{ url_for('alumno.ver_portada', material_id=material.id) }}"
                                                   target="_blank"
                                                   class="btn btn-sm btn-outline-info rounded-pill">
                                                    <i class="bi bi-image me-1"></i>Portada
                                                </a>
                                            {% endif %}
                                            <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('alumno.material', material_id=material.id) }}">
                                                <i class="bi bi-eye me-1"></i>Abrir material
                                            </a>
                                        </div>
                                    </article>
                                </div>
                            {% endfor %}
                        </div>
                    </section>
                {% else %}
                    <div class="card card-box p-5 text-center">
                        <i class="bi bi-journal-x fs-1 text-primary mb-3"></i>
                        <h4 class="fw-bold">No hay materiales publicados</h4>
                        <p class="text-muted mb-0">
                            Cuando el profesor publique materiales en alguna unidad de esta clase, aparecerán aquí.
                        </p>
                    </div>
                {% endfor %}
            </div>
        </section>
    </main>
</div>

<script>
    const buscarMaterial = document.getElementById("buscarMaterial");

    buscarMaterial.addEventListener("input", function () {
        const value = this.value.toLowerCase();

        document.querySelectorAll(".unidad-item").forEach(function (seccion) {
            let algunaVisible = false;

            seccion.querySelectorAll(".material-item").forEach(function (item) {
                const visible = item.textContent.toLowerCase().includes(value)
                    || seccion.querySelector(".unidad-header").textContent.toLowerCase().includes(value);

                item.style.display = visible ? "" : "none";

                if (visible) {
                    algunaVisible = true;
                }
            });

            seccion.style.display = algunaVisible ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/alumno/material.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>{{ material.titulo }} | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        :root{--azul:#0b5cad;--azul2:#063c78;--fondo:#f4f7fb;--texto:#172033;--borde:#dce6f3;--sombra:0 12px 30px rgba(15,23,42,.08)}
        *{box-sizing:border-box}
        body{background:var(--fondo);font-family:Arial,Helvetica,sans-serif;color:var(--texto);margin:0}
        .layout{display:flex;min-height:100vh}
        .sidebar{width:280px;background:linear-gradient(180deg,var(--azul2),var(--azul));color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}
        .brand-icon{width:48px;height:48px;background:white;color:var(--azul);border-radius:14px;display:grid;place-items:center;font-size:22px;flex-shrink:0}
        .brand strong,.brand small{color:white;display:block}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:700}
        .nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:white}
        .sidebar-footer p,.sidebar-footer small{color:white}
        .logout{color:white;text-decoration:none;font-weight:800}
        .main{margin-left:280px;width:calc(100% - 280px)}
        .topbar{height:72px;background:white;border-bottom:1px solid var(--borde);display:flex;align-items:center;padding:0 28px}
        .content{padding:30px}
        .card-box,.material-section,.resource-card{background:white;border:0;border-radius:22px;box-shadow:var(--sombra)}
        .material-section{border-left:5px solid var(--azul);padding:24px;margin-bottom:18px}
        .material-section p{line-height:1.75;white-space:pre-line}
        .resource-card{padding:22px;height:100%}
        .resource-preview{background:#f8fafc;border:1px solid var(--borde);border-radius:16px;padding:14px;margin:14px 0}
        .resource-image{max-width:100%;border-radius:14px}
        .resource-media{width:100%}
        .btn-primary{background:var(--azul);border-color:var(--azul)}
        .btn-primary:hover{background:var(--azul2);border-color:var(--azul2)}
        .badge{border-radius:999px}
        .unidad-pill{display:inline-flex;align-items:center;gap:8px;background:#eef6ff;color:var(--azul);border-radius:999px;padding:8px 16px;font-weight:700;margin-bottom:14px}
        .index-card{position:sticky;top:20px}
        .index-link{display:block;padding:9px 12px;border-radius:10px;color:#334155;text-decoration:none;font-weight:700;margin-bottom:4px}
        .index-link:hover,.index-link.active{background:#eef6ff;color:var(--azul)}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}.content{padding:20px}.index-card{position:relative;top:auto}}
    </style>
</head>

<body>
<div class="layout">

    <aside class="sidebar">
        <div class="brand">
            <div class="brand-icon">
                <i class="bi bi-mortarboard-fill"></i>
            </div>
            <div>
                <strong>LMS UPQ</strong>
                <small>Alumno</small>
            </div>
        </div>

        <nav>
            <a class="nav-link" href="{{ url_for('alumno.dashboard') }}">
                <i class="bi bi-speedometer2 me-2"></i>Dashboard
            </a>
            <a class="nav-link active" href="{{ url_for('alumno.clases') }}">
                <i class="bi bi-easel2 me-2"></i>Mis clases
            </a>
        </nav>

        <div class="sidebar-footer">
            <p class="mb-1">{{ current_user.nombre_completo }}</p>
            <small>{{ current_user.correo }}</small><br>
            <a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}">
                <i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión
            </a>
        </div>
    </aside>

    <main class="main">
        <header class="topbar">
            <strong>{{ material.titulo }}</strong>
        </header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">
                        {{ message }}
                    </div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-2 flex-wrap gap-3">
                <div>
                    <span class="unidad-pill">
                        <i class="bi bi-collection"></i>
                        {{ material.unidad.titulo }}
                    </span>
                </div>

                <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('alumno.detalle_clase', clase_id=material.unidad.clase_id) }}">
                    <i class="bi bi-arrow-left me-1"></i>Volver a la clase
                </a>
            </div>

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold mb-1">{{ material.titulo }}</h1>
                    <p class="text-muted mb-0">
                        {{ material.unidad.clase.materia.nombre }} · Grupo {{ material.unidad.clase.nombre_grupo }}
                    </p>
                </div>
            </div>

            <div class="card card-box p-4 mb-4">
                <div class="row g-3">
                    <div class="col-md-4">
                        <strong>Estado</strong>
                        <p class="mb-0"><span class="badge text-bg-success">Publicado</span></p>
                    </div>

                    <div class="col-md-4">
                        <strong>Descarga</strong>
                        <p class="mb-0">
                            {% if material.permite_descarga %}
                                <span class="badge text-bg-success">Permitida</span>
                            {% else %}
                                <span class="badge text-bg-secondary">Solo consulta</span>
                            {% endif %}
                        </p>
                    </div>

                    <div class="col-md-4">
                        <strong>Publicación</strong>
                        <p class="text-muted mb-0">
                            {% if material.fecha_publicacion %}
                                {{ material.fecha_publicacion.strftime('%d/%m/%Y %H:%M') }}
                            {% else %}
                                Sin fecha registrada
                            {% endif %}
                        </p>
                    </div>

                    {% if material.descripcion_corta %}
                        <div class="col-12">
                            <hr>
                            <strong>Descripción</strong>
                            <p class="text-muted mb-0">{{ material.descripcion_corta }}</p>
                        </div>
                    {% endif %}
                </div>
            </div>

            <div class="row g-4">
                <div class="col-lg-3">
                    <div class="card card-box p-3 index-card">
                        <h5 class="fw-bold mb-3">Contenido</h5>

                        <a class="index-link" href="#introduccion">Introducción</a>
                        <a class="index-link" href="#objetivo">Objetivo</a>
                        <a class="index-link" href="#metodologia">Metodología</a>
                        <a class="index-link" href="#detalles">Detalles</a>
                        <a class="index-link" href="#referencias">Referencias</a>
                        <a class="index-link" href="#conclusion">Conclusión</a>
                        <a class="index-link" href="#recursos">Recursos</a>
                    </div>
                </div>

                <div class="col-lg-9">
                    <section class="material-section" id="introduccion">
                        <h3 class="fw-bold"><i class="bi bi-1-circle text-primary me-2"></i>Introducción</h3>
                        <p class="mb-0">{{ material.introduccion }}</p>
                    </section>

                    <section class="material-section" id="objetivo">
                        <h3 class="fw-bold"><i class="bi bi-2-circle text-primary me-2"></i>Objetivo</h3>
                        <p class="mb-0">{{ material.objetivo }}</p>
                    </section>

                    <section class="material-section" id="metodologia">
                        <h3 class="fw-bold"><i class="bi bi-3-circle text-primary me-2"></i>Metodología de trabajo</h3>
                        <p class="mb-0">{{ material.metodologia_trabajo }}</p>
                    </section>

                    <section class="material-section" id="detalles">
                        <h3 class="fw-bold"><i class="bi bi-4-circle text-primary me-2"></i>Detalles del material</h3>
                        <p class="mb-0">{{ material.detalles_material }}</p>
                    </section>

                    <section class="material-section" id="referencias">
                        <h3 class="fw-bold"><i class="bi bi-5-circle text-primary me-2"></i>Referencias bibliográficas</h3>
                        <p class="mb-0">{{ material.referencias_bibliograficas }}</p>
                    </section>

                    <section class="material-section" id="conclusion">
                        <h3 class="fw-bold"><i class="bi bi-6-circle text-primary me-2"></i>Conclusión del material</h3>
                        <p class="mb-0">{{ material.conclusion }}</p>
                    </section>

                    <section id="recursos" class="mt-4">
                        <div class="mb-3">
                            <h3 class="fw-bold mb-1">Recursos del material</h3>
                            <p class="text-muted mb-0">Archivos y recursos multimedia agregados por el profesor.</p>
                        </div>

                        {% if material.recursos %}
                            <div class="row g-4">
                                {% for recurso in material.recursos %}
                                    <div class="col-md-6">
                                        <article class="resource-card">
                                            <div class="d-flex align-items-start gap-3 mb-3">
                                                <div class="fs-2 text-primary">
                                                    {% if recurso.tipo == "IMAGEN" %}
                                                        <i class="bi bi-image"></i>
                                                    {% elif recurso.tipo == "VIDEO" %}
                                                        <i class="bi bi-play-btn"></i>
                                                    {% elif recurso.tipo == "AUDIO" %}
                                                        <i class="bi bi-music-note-beamed"></i>
                                                    {% elif recurso.tipo == "DOCUMENTO" %}
                                                        <i class="bi bi-file-earmark-text"></i>
                                                    {% else %}
                                                        <i class="bi bi-paperclip"></i>
                                                    {% endif %}
                                                </div>

                                                <div>
                                                    <h5 class="fw-bold mb-1">{{ recurso.nombre_original }}</h5>
                                                    <p class="text-muted mb-0">{{ recurso.tipo }}</p>
                                                </div>
                                            </div>

                                            {% if recurso.descripcion %}
                                                <p>{{ recurso.descripcion }}</p>
                                            {% endif %}

                                            {% set ver_url = url_for('alumno.ver_recurso', recurso_id=recurso.id) %}

                                            {% if recurso.tipo == "IMAGEN" %}
                                                <div class="resource-preview">
                                                    <img src="{{ ver_url }}" alt="{{ recurso.texto_alternativo or recurso.nombre_original }}" class="resource-image">
                                                </div>
                                            {% elif recurso.tipo == "VIDEO" %}
                                                <div class="resource-preview">
                                                    <video controls class="resource-media">
                                                        <source src="{{ ver_url }}" type="{{ recurso.mime_type or 'video/mp4' }}">
                                                    </video>
                                                </div>
                                            {% elif recurso.tipo == "AUDIO" %}
                                                <div class="resource-preview">
                                                    <audio controls class="resource-media">
                                                        <source src="{{ ver_url }}" type="{{ recurso.mime_type or 'audio/mpeg' }}">
                                                    </audio>
                                                </div>
                                            {% endif %}

                                            <div class="d-flex gap-2 flex-wrap">
                                                <a href="{{ ver_url }}" target="_blank" class="btn btn-outline-primary rounded-pill px-4">
                                                    <i class="bi bi-eye me-1"></i>Ver
                                                </a>

                                                {% if material.permite_descarga %}
                                                    <a href="{{ url_for('alumno.descargar_recurso', recurso_id=recurso.id) }}" class="btn btn-primary rounded-pill px-4">
                                                        <i class="bi bi-download me-1"></i>Descargar
                                                    </a>
                                                {% endif %}
                                            </div>
                                        </article>
                                    </div>
                                {% endfor %}
                            </div>
                        {% else %}
                            <div class="card card-box p-4">
                                <p class="text-muted mb-0">Este material no tiene recursos adjuntos.</p>
                            </div>
                        {% endif %}
                    </section>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    const links = document.querySelectorAll(".index-link");
    const sections = document.querySelectorAll(".material-section, #recursos");

    function marcarIndice() {
        let current = "";

        sections.forEach(function (section) {
            const top = section.offsetTop - 120;

            if (window.scrollY >= top) {
                current = section.getAttribute("id");
            }
        });

        links.forEach(function (link) {
            link.classList.remove("active");

            if (link.getAttribute("href") === "#" + current) {
                link.classList.add("active");
            }
        });
    }

    links.forEach(function (link) {
        link.addEventListener("click", function (event) {
            event.preventDefault();

            const target = document.querySelector(this.getAttribute("href"));

            if (target) {
                window.scrollTo({
                    top: target.offsetTop - 90,
                    behavior: "smooth"
                });
            }
        });
    });

    window.addEventListener("scroll", marcarIndice);
    marcarIndice();
</script>
</body>
</html>
````

## File: LMS-main/templates/auth/login.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>{{ titulo }} | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <!-- Bootstrap -->
    <link
        href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
        rel="stylesheet"
    >

    <!-- Bootstrap Icons -->
    <link
        href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css"
        rel="stylesheet"
    >

    <style>
        :root {
            --azul-oscuro: #071d37;
            --azul-profundo: #082f68;
            --azul-medio: #0b5cad;
            --azul-claro: #5ec7f7;
            --blanco: #ffffff;
        }

        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            min-height: 100vh;
            font-family: Arial, Helvetica, sans-serif;
            background:
                radial-gradient(circle at 15% 20%, rgba(144, 224, 255, 0.85), transparent 32%),
                radial-gradient(circle at 85% 25%, rgba(66, 153, 225, 0.80), transparent 36%),
                radial-gradient(circle at 20% 85%, rgba(30, 174, 219, 0.75), transparent 34%),
                linear-gradient(135deg, #dff8ff 0%, #52c7f3 32%, #0b5cad 68%, #08245a 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
            color: var(--blanco);
            padding: 24px;
        }

        body::before {
            content: "";
            position: fixed;
            inset: 0;
            background:
                linear-gradient(180deg, rgba(255,255,255,0.15), transparent 35%),
                radial-gradient(circle at 70% 80%, rgba(3, 18, 50, 0.35), transparent 45%);
            pointer-events: none;
        }

        .login-wrapper {
            position: relative;
            z-index: 2;
            width: min(1050px, 100%);
            min-height: 620px;
            display: grid;
            grid-template-columns: 1.1fr 0.9fr;
            align-items: center;
            gap: 46px;
        }

        .login-hero {
            text-align: left;
            animation: fadeUp 1s ease both;
        }

        .login-title {
            font-size: clamp(3.2rem, 7vw, 7rem);
            font-weight: 300;
            letter-spacing: 10px;
            line-height: 1;
            color: white;
            margin: 0 0 22px;
            text-shadow:
                0 8px 28px rgba(4, 20, 50, 0.35),
                0 0 35px rgba(255, 255, 255, 0.22);
            animation: titleReveal 1.25s ease both;
        }

        .login-subtitle {
            max-width: 520px;
            color: rgba(255, 255, 255, 0.86);
            font-size: 16px;
            line-height: 1.7;
            font-weight: 700;
            animation: fadeUp 1.15s ease both;
            animation-delay: 0.2s;
        }

        .role-pill {
            display: inline-flex;
            align-items: center;
            gap: 8px;
            margin-bottom: 24px;
            background: rgba(255,255,255,0.16);
            color: white;
            border: 1px solid rgba(255,255,255,0.34);
            border-radius: 999px;
            padding: 10px 17px;
            font-size: 14px;
            font-weight: 800;
            backdrop-filter: blur(14px);
            animation: fadeUp 1s ease both;
        }

        .login-card {
            width: 100%;
            background: rgba(255, 255, 255, 0.18);
            border: 1px solid rgba(255, 255, 255, 0.34);
            border-radius: 30px;
            backdrop-filter: blur(22px);
            box-shadow: 0 30px 70px rgba(7, 29, 55, 0.30);
            padding: 34px;
            animation: fadeUp 1.1s ease both;
            animation-delay: 0.15s;
        }

        .login-card h2 {
            margin: 0 0 8px;
            color: white;
            font-size: 28px;
            font-weight: 800;
        }

        .login-card p {
            margin-bottom: 24px;
            color: rgba(255, 255, 255, 0.78);
            font-weight: 600;
        }

        .form-label {
            color: white;
            font-weight: 800;
            margin-bottom: 8px;
        }

        .input-group-custom {
            position: relative;
            margin-bottom: 20px;
        }

        .input-group-custom i {
            position: absolute;
            left: 17px;
            top: 50%;
            transform: translateY(-50%);
            color: rgba(7, 29, 55, 0.70);
            font-size: 18px;
        }

        .form-control {
            border: 1px solid rgba(255, 255, 255, 0.50);
            border-radius: 999px;
            padding: 15px 18px 15px 48px;
            background: rgba(255, 255, 255, 0.72);
            color: #071d37;
            font-weight: 700;
            outline: none;
            box-shadow: none;
        }

        .form-control::placeholder {
            color: rgba(7, 29, 55, 0.55);
        }

        .form-control:focus {
            background: rgba(255, 255, 255, 0.92);
            border-color: white;
            box-shadow: 0 0 0 4px rgba(255, 255, 255, 0.20);
        }

        .actions {
            display: flex;
            gap: 14px;
            flex-wrap: wrap;
            margin-top: 26px;
        }

        .btn-login {
            border: 0;
            border-radius: 999px;
            padding: 14px 28px;
            font-weight: 900;
            min-width: 160px;
            background: rgba(7, 29, 55, 0.94);
            color: white;
            box-shadow: 0 18px 38px rgba(7, 29, 55, 0.24);
            transition: all 0.25s ease;
        }

        .btn-login:hover {
            background: rgba(2, 12, 30, 0.98);
            transform: translateY(-3px);
        }

        .btn-back {
            border-radius: 999px;
            padding: 14px 28px;
            font-weight: 900;
            min-width: 160px;
            text-decoration: none;
            text-align: center;
            color: white;
            background: rgba(255, 255, 255, 0.22);
            border: 1px solid rgba(255, 255, 255, 0.38);
            transition: all 0.25s ease;
        }

        .btn-back:hover {
            color: white;
            background: rgba(255, 255, 255, 0.32);
            transform: translateY(-3px);
        }

        .flash-wrapper {
            position: fixed;
            top: 22px;
            right: 22px;
            z-index: 20;
            display: grid;
            gap: 10px;
            width: min(380px, calc(100% - 44px));
        }

        .flash-message {
            border-radius: 16px;
            padding: 14px 16px;
            font-weight: 800;
            backdrop-filter: blur(14px);
            border: 1px solid rgba(255,255,255,0.32);
            box-shadow: 0 16px 34px rgba(7, 29, 55, 0.20);
        }

        .flash-message.success {
            background: rgba(220, 252, 231, 0.92);
            color: #166534;
        }

        .flash-message.danger,
        .flash-message.error {
            background: rgba(254, 226, 226, 0.92);
            color: #991b1b;
        }

        .flash-message.warning {
            background: rgba(254, 243, 199, 0.92);
            color: #92400e;
        }

        .footer-text {
            position: fixed;
            left: 24px;
            bottom: 24px;
            z-index: 3;
            font-size: 13px;
            font-weight: 700;
            color: rgba(255, 255, 255, 0.72);
        }

        @keyframes fadeUp {
            from {
                opacity: 0;
                transform: translateY(26px);
            }

            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @keyframes titleReveal {
            from {
                opacity: 0;
                letter-spacing: 24px;
                filter: blur(10px);
                transform: scale(0.96);
            }

            to {
                opacity: 1;
                letter-spacing: 10px;
                filter: blur(0);
                transform: scale(1);
            }
        }

        @media (max-width: 900px) {
            body {
                overflow: auto;
            }

            .login-wrapper {
                grid-template-columns: 1fr;
                min-height: auto;
                gap: 26px;
                padding: 50px 0;
            }

            .login-hero {
                text-align: center;
            }

            .login-subtitle {
                margin: 0 auto;
            }

            .login-title {
                font-size: 4.4rem;
                letter-spacing: 7px;
            }

            .login-card {
                max-width: 560px;
                margin: 0 auto;
            }

            .actions {
                justify-content: center;
            }
        }

        @media (max-width: 520px) {
            body {
                padding: 18px;
            }

            .login-title {
                font-size: 3rem;
                letter-spacing: 4px;
            }

            .login-card {
                padding: 24px;
                border-radius: 24px;
            }

            .btn-login,
            .btn-back {
                width: 100%;
            }

            .footer-text {
                display: none;
            }
        }
    </style>
</head>

<body>

    {% with messages = get_flashed_messages(with_categories=true) %}
        {% if messages %}
            <div class="flash-wrapper">
                {% for category, message in messages %}
                    <div class="flash-message {{ category }}">
                        {{ message }}
                    </div>
                {% endfor %}
            </div>
        {% endif %}
    {% endwith %}

    <main class="login-wrapper">

        <section class="login-hero">

            <div class="role-pill">
                {% if tipo_usuario == "alumno" %}
                    <i class="bi bi-mortarboard-fill"></i>
                    Acceso Alumno
                {% elif tipo_usuario == "profesor" %}
                    <i class="bi bi-person-workspace"></i>
                    Acceso Profesor
                {% elif tipo_usuario == "administrador" %}
                    <i class="bi bi-gear-fill"></i>
                    Acceso Administrativo
                {% else %}
                    <i class="bi bi-box-arrow-in-right"></i>
                    Acceso LMS
                {% endif %}
            </div>

            <h1 class="login-title">
                Iniciar<br>Sesión
            </h1>

            <p class="login-subtitle">
                Plataforma LMS de la Universidad Politécnica de Querétaro.
            </p>

        </section>

        <section class="login-card">

            <h2>{{ titulo }}</h2>

            <p>
                Ingresa con tu correo institucional y contraseña.
            </p>

            <form method="post">

                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <label for="correo" class="form-label">
                    Correo institucional
                </label>

                <div class="input-group-custom">
                    <i class="bi bi-envelope-fill"></i>

                    <input
                        id="correo"
                        name="correo"
                        type="email"
                        class="form-control"
                        autocomplete="email"
                        placeholder="ejemplo@upq.edu.mx"
                        required
                    >
                </div>

                <label for="password" class="form-label">
                    Contraseña
                </label>

                <div class="input-group-custom">
                    <i class="bi bi-lock-fill"></i>

                    <input
                        id="password"
                        name="password"
                        type="password"
                        class="form-control"
                        autocomplete="current-password"
                        placeholder="Ingresa tu contraseña"
                        required
                    >
                </div>

                <div class="actions">
                    <button type="submit" class="btn-login">
                        <i class="bi bi-box-arrow-in-right me-1"></i>
                        Ingresar
                    </button>

                    <a href="{{ url_for('bienvenida') }}" class="btn-back">
                        Regresar
                    </a>
                </div>

            </form>

        </section>

    </main>

    <div class="footer-text">
        LMS UPQ · Universidad Politécnica de Querétaro · 2026
    </div>

    <script>
        document.addEventListener("DOMContentLoaded", function () {
            const flashes = document.querySelectorAll(".flash-message");

            flashes.forEach(function (message) {
                setTimeout(function () {
                    message.style.opacity = "0";
                    message.style.transform = "translateY(-10px)";
                    message.style.transition = "all .3s ease";

                    setTimeout(function () {
                        message.remove();
                    }, 300);
                }, 4200);
            });
        });
    </script>

</body>
</html>
````

## File: LMS-main/templates/errors/403.html
````html
{% extends "base.html" %}

{% block title %}
Acceso denegado | LMS UPQ
{% endblock %}

{% block content %}

<section class="section-head">
    <h1>Acceso denegado</h1>
    <p>No tienes permisos para acceder a esta sección.</p>
</section>

<section class="form-card">
    <p>
        Esta página está protegida por permisos de usuario. Verifica que hayas
        iniciado sesión con el rol correcto.
    </p>

    <div class="form-actions">
        <a href="{{ url_for('bienvenida') }}" class="button">
            Volver al inicio
        </a>

        <a href="{{ url_for('auth.logout') }}" class="button secondary">
            Cerrar sesión
        </a>
    </div>
</section>

{% endblock %}
````

## File: LMS-main/templates/errors/404.html
````html
{% extends "base.html" %}

{% block title %}
Página no encontrada | LMS UPQ
{% endblock %}

{% block content %}

<section class="section-head">
    <h1>Página no encontrada</h1>
    <p>La página que intentas abrir no existe o fue movida.</p>
</section>

<section class="form-card">
    <p>
        Revisa la dirección de la página o vuelve al inicio de la plataforma.
    </p>

    <div class="form-actions">
        <a href="{{ url_for('bienvenida') }}" class="button">
            Volver al inicio
        </a>
    </div>
</section>

{% endblock %}
````

## File: LMS-main/templates/errors/500.html
````html
{% extends "base.html" %}

{% block title %}
Error del servidor | LMS UPQ
{% endblock %}

{% block content %}

<section class="section-head">
    <h1>Error del servidor</h1>
    <p>Ocurrió un problema interno al procesar la solicitud.</p>
</section>

<section class="form-card">
    <p>
        Intenta nuevamente. Si el problema continúa, revisa la consola de Flask
        para identificar el error técnico.
    </p>

    <div class="form-actions">
        <a href="{{ url_for('bienvenida') }}" class="button">
            Volver al inicio
        </a>
    </div>
</section>

{% endblock %}
````

## File: LMS-main/templates/profesor/clases.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Mis clases | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .card-box{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08)}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        .table th{background:#f8fafc}.badge{border-radius:999px}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon"><i class="bi bi-person-workspace"></i></div><div><strong>LMS UPQ</strong><br><small>Profesor</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link active" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Mis clases</strong></header>

        <section class="content">
            <div class="mb-4">
                <h1 class="fw-bold">Mis clases</h1>
                <p class="text-muted">Clases asignadas al profesor. Entra a una clase para gestionar sus unidades y materiales.</p>
            </div>

            <div class="card card-box p-4">
                <input id="buscarTabla" class="form-control rounded-pill mb-3" placeholder="Buscar clase, materia o grupo...">

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Código</th>
                                <th>Materia</th>
                                <th>Periodo</th>
                                <th>Grupo</th>
                                <th>Estado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody id="tablaDatos">
                            {% for clase in clases %}
                                <tr>
                                    <td><strong class="text-primary">{{ clase.codigo_clase }}</strong></td>
                                    <td>{{ clase.materia.nombre }}</td>
                                    <td>{{ clase.periodo.nombre }}</td>
                                    <td>{{ clase.nombre_grupo }}</td>
                                    <td>
                                        {% if clase.activa %}
                                            <span class="badge text-bg-success">Activa</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Inactiva</span>
                                        {% endif %}
                                    </td>
                                    <td>
                                        <a class="btn btn-sm btn-outline-primary" href="{{ url_for('profesor.detalle_clase', clase_id=clase.id) }}">
                                            <i class="bi bi-eye"></i> Ver detalle
                                        </a>
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="6" class="text-center text-muted py-4">No tienes clases asignadas.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.getElementById("buscarTabla").addEventListener("input", function () {
        const value = this.value.toLowerCase();
        document.querySelectorAll("#tablaDatos tr").forEach(row => {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/profesor/compartir_material.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Compartir material | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px;max-width:850px}
        .check-card{border:1px solid #dce6f3;border-radius:14px;padding:14px;margin-bottom:10px;background:#f8fafc}
        .check-card:hover{background:#eef6ff}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon"><i class="bi bi-person-workspace"></i></div><div><strong>LMS UPQ</strong><br><small>Profesor</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link active" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Compartir material</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <h1 class="fw-bold">Compartir material</h1>
            <p class="text-muted">
                <strong>{{ material.titulo }}</strong><br>
                Autoriza a otros profesores a ver y usar este material. Solo tú puedes seguir editándolo, publicarlo o archivarlo.
            </p>

            <form method="post" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="mb-3 d-flex gap-2 flex-wrap">
                    <button type="button" class="btn btn-outline-primary rounded-pill" id="seleccionarTodos">Seleccionar todos</button>
                    <button type="button" class="btn btn-outline-secondary rounded-pill" id="limpiarSeleccion">Limpiar selección</button>
                    <input id="buscarProfesor" class="form-control rounded-pill" style="max-width:300px" placeholder="Buscar profesor...">
                </div>

                <div id="listaProfesores">
                    {% for profesor in otros_profesores %}
                        <label class="check-card d-flex align-items-center gap-3 profesor-item">
                            <input class="form-check-input" type="checkbox" name="colaboradores" value="{{ profesor.id }}" {% if profesor.id in autorizados %}checked{% endif %}>
                            <span>
                                <strong>{{ profesor.usuario.nombre_completo }}</strong><br>
                                <small class="text-muted">{{ profesor.numero_empleado }}{% if profesor.especialidad %} · {{ profesor.especialidad }}{% endif %}</small>
                            </span>
                        </label>
                    {% else %}
                        <p class="text-muted">No hay otros profesores activos registrados.</p>
                    {% endfor %}
                </div>

                <div class="mt-4 d-flex gap-2">
                    <button class="btn btn-primary rounded-pill px-4" type="submit">Guardar autorizaciones</button>
                    <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('profesor.detalle_material', material_id=material.id) }}">Cancelar</a>
                </div>
            </form>
        </section>
    </main>
</div>

<script>
    document.getElementById("seleccionarTodos").onclick = () => document.querySelectorAll("[name='colaboradores']").forEach(c => c.checked = true);
    document.getElementById("limpiarSeleccion").onclick = () => document.querySelectorAll("[name='colaboradores']").forEach(c => c.checked = false);

    document.getElementById("buscarProfesor").addEventListener("input", function () {
        const value = this.value.toLowerCase();
        document.querySelectorAll(".profesor-item").forEach(item => {
            item.style.display = item.textContent.toLowerCase().includes(value) ? "flex" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/profesor/creacion.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Crear material | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link
        href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
        rel="stylesheet"
    >

    <link
        href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css"
        rel="stylesheet"
    >

    <style>
        :root {
            --azul-principal: #0b5cad;
            --azul-oscuro: #063c78;
            --fondo: #f4f7fb;
            --texto: #172033;
            --borde: #dce6f3;
            --sombra: 0 12px 30px rgba(15, 23, 42, 0.08);
        }

        * {
            box-sizing: border-box;
        }

        body {
            background: var(--fondo);
            font-family: Arial, Helvetica, sans-serif;
            color: var(--texto);
            margin: 0;
        }

        .layout {
            display: flex;
            min-height: 100vh;
        }

        .sidebar {
            width: 280px;
            background: linear-gradient(180deg, var(--azul-oscuro), var(--azul-principal));
            color: white;
            position: fixed;
            top: 0;
            bottom: 0;
            left: 0;
            padding: 24px 18px;
            display: flex;
            flex-direction: column;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 30px;
        }

        .brand-icon {
            width: 48px;
            height: 48px;
            background: white;
            color: var(--azul-principal);
            border-radius: 14px;
            display: grid;
            place-items: center;
            font-weight: 800;
            font-size: 22px;
        }

        .nav-link {
            color: white;
            border-radius: 12px;
            padding: 12px 14px;
            margin-bottom: 8px;
            font-weight: 600;
        }

        .nav-link:hover,
        .nav-link.active {
            background: rgba(255, 255, 255, 0.16);
            color: white;
        }

        .sidebar-footer {
            margin-top: auto;
            font-size: 14px;
            color: #d9ecff;
        }

        .logout {
            color: white;
            text-decoration: none;
            font-weight: 700;
        }

        .main {
            margin-left: 280px;
            width: calc(100% - 280px);
        }

        .topbar {
            height: 72px;
            background: white;
            border-bottom: 1px solid var(--borde);
            display: flex;
            align-items: center;
            padding: 0 28px;
        }

        .content {
            padding: 30px;
        }

        .context-banner {
            background: #eef6ff;
            border: 1px solid #cfe6fb;
            border-radius: 16px;
            padding: 16px 20px;
            margin-bottom: 22px;
            display: flex;
            align-items: center;
            gap: 14px;
        }

        .context-banner i {
            font-size: 24px;
            color: var(--azul-principal);
        }

        .form-card {
            background: white;
            border: 0;
            border-radius: 22px;
            box-shadow: var(--sombra);
            padding: 28px;
        }

        .form-control,
        .form-select {
            border-radius: 12px;
            padding: 12px;
            border: 1px solid var(--borde);
        }

        .form-control:focus,
        .form-select:focus {
            border-color: var(--azul-principal);
            box-shadow: 0 0 0 4px rgba(11, 92, 173, 0.12);
        }

        .btn-primary {
            background: var(--azul-principal);
            border-color: var(--azul-principal);
        }

        .btn-primary:hover {
            background: var(--azul-oscuro);
            border-color: var(--azul-oscuro);
        }

        .usk-section {
            border-left: 5px solid var(--azul-principal);
            background: #f8fafc;
            border-radius: 16px;
            padding: 18px;
        }

        .student-box {
            background: #f8fafc;
            border: 1px solid var(--borde);
            border-radius: 14px;
            padding: 12px;
            margin-bottom: 8px;
        }

        .preview-section {
            border-bottom: 1px solid #e5edf7;
            padding-bottom: 14px;
            margin-bottom: 14px;
        }

        .resource-row {
            background: #f8fafc;
            border: 1px solid var(--borde);
            border-radius: 16px;
            padding: 16px;
            margin-bottom: 12px;
        }

        .counter {
            font-size: 13px;
            font-weight: 700;
        }

        .counter.ok {
            color: #64748b;
        }

        .counter.bad {
            color: #dc2626;
        }

        .small-help {
            font-size: 13px;
            color: #64748b;
            margin-top: 6px;
        }

        .file-list {
            list-style: none;
            padding-left: 0;
            margin: 10px 0 0;
            display: grid;
            gap: 6px;
        }

        .file-list li {
            background: #eef6ff;
            border: 1px solid #d8eafe;
            border-radius: 10px;
            padding: 8px 10px;
            font-size: 13px;
            color: #0b4f9c;
            font-weight: 700;
        }

        .alert-client {
            display: none;
            border-radius: 16px;
            padding: 14px 16px;
            font-weight: 700;
            margin-bottom: 18px;
        }

        .alert-client.show {
            display: block;
        }

        @media(max-width: 900px) {
            .sidebar {
                position: relative;
                width: 100%;
            }

            .layout {
                display: block;
            }

            .main {
                margin-left: 0;
                width: 100%;
            }

            .content {
                padding: 20px;
            }
        }
    </style>
</head>

<body>

<div class="layout">

    <aside class="sidebar">

        <div class="brand">
            <div class="brand-icon">
                <i class="bi bi-person-workspace"></i>
            </div>

            <div>
                <strong>LMS UPQ</strong><br>
                <small>Profesor</small>
            </div>
        </div>

        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}">
                <i class="bi bi-speedometer2 me-2"></i>
                Dashboard
            </a>

            <a class="nav-link active" href="{{ url_for('profesor.clases') }}">
                <i class="bi bi-easel2 me-2"></i>
                Mis clases
            </a>

            <a class="nav-link" href="{{ url_for('profesor.materiales') }}">
                <i class="bi bi-journal-richtext me-2"></i>
                Materiales
            </a>

            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}">
                <i class="bi bi-people me-2"></i>
                Compartidos conmigo
            </a>
        </nav>

        <div class="sidebar-footer">
            <p class="mb-1">{{ current_user.nombre_completo }}</p>
            <small>{{ current_user.correo }}</small><br>

            <a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}">
                <i class="bi bi-box-arrow-right me-1"></i>
                Cerrar sesión
            </a>
        </div>

    </aside>

    <main class="main">

        <header class="topbar">
            <strong>Crear material</strong>
        </header>

        <section class="content">

            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">
                        {{ message }}
                    </div>
                {% endfor %}
            {% endwith %}

            <div id="clientAlert" class="alert alert-danger alert-client"></div>

            <div class="mb-4">
                <h1 class="fw-bold">Crear material educativo</h1>
                <p class="text-muted">
                    Completa la estructura obligatoria basada en la metodología Uskov.
                </p>
            </div>

            <div class="context-banner">
                <i class="bi bi-diagram-3"></i>
                <div>
                    <strong>{{ unidad.clase.materia.nombre }}</strong> · Grupo {{ unidad.clase.nombre_grupo }} · {{ unidad.clase.periodo.nombre }}<br>
                    <span class="text-muted">Unidad: {{ unidad.titulo }}</span>
                </div>
            </div>

            <form method="post" enctype="multipart/form-data" class="form-card" id="materialForm">

                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="row g-3 mb-4">

                    <div class="col-md-12">
                        <label class="form-label fw-bold">
                            Título
                        </label>

                        <input
                            class="form-control"
                            name="titulo"
                            maxlength="200"
                            value="{{ material.titulo or '' }}"
                            required
                        >

                        <div class="small-help">
                            Máximo 200 caracteres.
                        </div>
                    </div>

                    <div class="col-12">
                        <label class="form-label fw-bold">
                            Descripción corta
                        </label>

                        <textarea
                            class="form-control"
                            name="descripcion_corta"
                            id="descripcion_corta"
                            maxlength="500"
                            rows="3"
                            placeholder="Resumen breve del material. Máximo 500 caracteres."
                        >{{ material.descripcion_corta or '' }}</textarea>

                        <div class="d-flex justify-content-between mt-1">
                            <small class="text-muted">
                                Este campo es breve. El contenido largo debe ir en las secciones Uskov.
                            </small>

                            <small class="counter ok" id="descripcionCounter">
                                0/500
                            </small>
                        </div>
                    </div>

                </div>

                <div class="usk-section mb-3">
                    <label class="form-label fw-bold">
                        Introducción
                    </label>

                    <textarea
                        class="form-control"
                        name="introduccion"
                        rows="6"
                        minlength="20"
                        required
                    >{{ material.introduccion or '' }}</textarea>

                    <div class="small-help">
                        Explica el contexto inicial del tema.
                    </div>
                </div>

                <div class="usk-section mb-3">
                    <label class="form-label fw-bold">
                        Objetivo
                    </label>

                    <textarea
                        class="form-control"
                        name="objetivo"
                        rows="5"
                        minlength="20"
                        required
                    >{{ material.objetivo or '' }}</textarea>

                    <div class="small-help">
                        Describe qué debe lograr o comprender el alumno.
                    </div>
                </div>

                <div class="usk-section mb-3">
                    <label class="form-label fw-bold">
                        Metodología de trabajo
                    </label>

                    <textarea
                        class="form-control"
                        name="metodologia_trabajo"
                        rows="6"
                        minlength="20"
                        required
                    >{{ material.metodologia_trabajo or '' }}</textarea>

                    <div class="small-help">
                        Indica cómo debe estudiar, resolver o trabajar el material.
                    </div>
                </div>

                <div class="usk-section mb-3">
                    <label class="form-label fw-bold">
                        Detalles del material
                    </label>

                    <textarea
                        class="form-control"
                        name="detalles_material"
                        rows="7"
                        minlength="20"
                        required
                    >{{ material.detalles_material or '' }}</textarea>

                    <div class="small-help">
                        Coloca aquí el desarrollo principal del contenido.
                    </div>
                </div>

                <div class="usk-section mb-3">
                    <label class="form-label fw-bold">
                        Referencias bibliográficas
                    </label>

                    <textarea
                        class="form-control"
                        name="referencias_bibliograficas"
                        rows="5"
                        minlength="10"
                        required
                    >{{ material.referencias_bibliograficas or '' }}</textarea>
                </div>

                <div class="usk-section mb-4">
                    <label class="form-label fw-bold">
                        Conclusión del material
                    </label>

                    <textarea
                        class="form-control"
                        name="conclusion"
                        rows="5"
                        minlength="20"
                        required
                    >{{ material.conclusion or '' }}</textarea>
                </div>

                <div class="row g-3 mb-4">

                    <div class="col-md-6">
                        <label class="form-label fw-bold">
                            Portada opcional
                        </label>

                        <input
                            class="form-control"
                            type="file"
                            name="portada"
                            id="portada"
                            accept=".jpg,.jpeg,.png,.webp"
                        >

                        <div class="small-help">
                            Formatos permitidos: JPG, PNG, WEBP.
                        </div>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">
                            Descripción general de recursos
                        </label>

                        <textarea
                            class="form-control"
                            name="descripcion_recurso"
                            maxlength="500"
                            rows="3"
                            placeholder="Descripción general para los archivos adjuntos."
                        ></textarea>

                        <div class="small-help">
                            Máximo 500 caracteres.
                        </div>
                    </div>

                    <div class="col-md-12">
                        <label class="form-label fw-bold">
                            Texto alternativo para imágenes
                        </label>

                        <input
                            class="form-control"
                            name="texto_alternativo"
                            maxlength="300"
                            placeholder="Descripción breve para accesibilidad."
                        >

                        <div class="small-help">
                            Máximo 300 caracteres.
                        </div>
                    </div>

                </div>

                <div class="mb-4">

                    <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-2">
                        <div>
                            <h5 class="fw-bold mb-1">
                                Recursos multimedia
                            </h5>

                            <p class="text-muted mb-0">
                                Puedes agregar varios archivos. Todos se guardarán como recursos del material.
                            </p>
                        </div>

                        <button
                            type="button"
                            class="btn btn-outline-primary rounded-pill"
                            id="addResource"
                        >
                            <i class="bi bi-plus-circle me-1"></i>
                            Agregar otro recurso
                        </button>
                    </div>

                    <div id="resourcesContainer">

                        <div class="resource-row">
                            <label class="form-label fw-bold">
                                Archivo de recurso
                            </label>

                            <input
                                class="form-control resource-input"
                                type="file"
                                name="recursos"
                                accept=".pdf,.jpg,.jpeg,.png,.gif,.webp,.mp4,.webm,.mp3,.wav,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt"
                            >

                            <div class="small-help">
                                Formatos: PDF, imágenes, video, audio, Word, PowerPoint, Excel y TXT.
                            </div>
                        </div>

                    </div>

                    <ul id="selectedFiles" class="file-list"></ul>

                </div>

                <div class="row g-3 mb-4">

                    <div class="col-md-6">
                        <label class="form-label fw-bold">
                            Alcance
                        </label>

                        <select class="form-select" name="alcance" id="alcance">
                            <option
                                value="TODA_LA_CLASE"
                                {% if material.alcance == "TODA_LA_CLASE" or not material.alcance %}selected{% endif %}
                            >
                                Toda la clase
                            </option>

                            <option
                                value="ALUMNOS_SELECCIONADOS"
                                {% if material.alcance == "ALUMNOS_SELECCIONADOS" %}selected{% endif %}
                            >
                                Alumnos seleccionados
                            </option>
                        </select>
                    </div>

                    <div class="col-md-6 d-flex align-items-end">
                        <div class="form-check form-switch">
                            <input
                                class="form-check-input"
                                type="checkbox"
                                name="permite_descarga"
                                id="permite_descarga"
                                {% if material.permite_descarga %}checked{% endif %}
                            >

                            <label class="form-check-label fw-bold" for="permite_descarga">
                                Permitir descarga de archivos
                            </label>
                        </div>
                    </div>

                </div>

                <div class="mb-4" id="alumnosBox" hidden>

                    <h5 class="fw-bold">
                        Seleccionar alumnos
                    </h5>

                    <p class="text-muted">
                        Solo los alumnos seleccionados podrán ver el material.
                    </p>

                    {% if alumnos %}
                        {% for alumno in alumnos %}
                            <label class="student-box d-flex gap-3 align-items-center">
                                <input
                                    class="form-check-input"
                                    type="checkbox"
                                    name="alumnos"
                                    value="{{ alumno.id }}"
                                >

                                <span>
                                    <strong>{{ alumno.usuario.nombre_completo }}</strong><br>
                                    <small class="text-muted">{{ alumno.matricula }}</small>
                                </span>
                            </label>
                        {% endfor %}
                    {% else %}
                        <p class="text-muted">
                            No hay alumnos inscritos en esta clase todavía.
                        </p>
                    {% endif %}

                </div>

                <div class="d-flex gap-2 flex-wrap">
                    <button
                        type="submit"
                        name="accion"
                        value="borrador"
                        class="btn btn-outline-primary rounded-pill px-4"
                    >
                        <i class="bi bi-save me-1"></i>
                        Guardar borrador
                    </button>

                    <button
                        type="button"
                        class="btn btn-outline-secondary rounded-pill px-4"
                        id="previewButton"
                    >
                        <i class="bi bi-eye me-1"></i>
                        Vista previa
                    </button>

                    <button
                        type="submit"
                        name="accion"
                        value="publicar"
                        class="btn btn-primary rounded-pill px-4"
                    >
                        <i class="bi bi-cloud-check me-1"></i>
                        Publicar
                    </button>

                    <a
                        class="btn btn-outline-secondary rounded-pill px-4"
                        href="{{ url_for('profesor.detalle_unidad', unidad_id=unidad.id) }}"
                    >
                        Cancelar
                    </a>
                </div>

            </form>

            <section class="form-card mt-4" id="preview" hidden></section>

        </section>

    </main>

</div>

<script>
    const MAX_DESCRIPCION_CORTA = 500;
    const MAX_TITULO = 200;
    const MAX_DESCRIPCION_RECURSO = 500;
    const MAX_TEXTO_ALT = 300;
    const MAX_TOTAL_BYTES = 2147483648;

    const ALLOWED_EXTENSIONS = [
        "pdf",
        "jpg",
        "jpeg",
        "png",
        "gif",
        "webp",
        "mp4",
        "webm",
        "mp3",
        "wav",
        "doc",
        "docx",
        "ppt",
        "pptx",
        "xls",
        "xlsx",
        "txt"
    ];

    const alcance = document.getElementById("alcance");
    const alumnosBox = document.getElementById("alumnosBox");
    const preview = document.getElementById("preview");
    const form = document.getElementById("materialForm");
    const clientAlert = document.getElementById("clientAlert");
    const descripcionCorta = document.getElementById("descripcion_corta");
    const descripcionCounter = document.getElementById("descripcionCounter");
    const resourcesContainer = document.getElementById("resourcesContainer");
    const selectedFiles = document.getElementById("selectedFiles");
    const addResource = document.getElementById("addResource");

    function mostrarError(mensaje) {
        clientAlert.textContent = mensaje;
        clientAlert.classList.add("show");
        clientAlert.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    function limpiarError() {
        clientAlert.textContent = "";
        clientAlert.classList.remove("show");
    }

    function actualizarAlumnos() {
        alumnosBox.hidden = alcance.value !== "ALUMNOS_SELECCIONADOS";
    }

    function limpiar(texto) {
        return String(texto || "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;")
            .replaceAll("\n", "<br>");
    }

    function extensionArchivo(nombre) {
        if (!nombre.includes(".")) {
            return "";
        }

        return nombre.split(".").pop().toLowerCase();
    }

    function bytesToHuman(bytes) {
        if (bytes >= 1073741824) {
            return (bytes / 1073741824).toFixed(2) + " GB";
        }

        if (bytes >= 1048576) {
            return (bytes / 1048576).toFixed(2) + " MB";
        }

        if (bytes >= 1024) {
            return (bytes / 1024).toFixed(2) + " KB";
        }

        return bytes + " B";
    }

    function obtenerArchivosSeleccionados() {
        const inputs = document.querySelectorAll(".resource-input");
        let files = [];

        inputs.forEach(function (input) {
            Array.from(input.files || []).forEach(function (file) {
                files.push(file);
            });
        });

        const portada = document.getElementById("portada");

        if (portada && portada.files && portada.files.length > 0) {
            files.push(portada.files[0]);
        }

        return files;
    }

    function actualizarListaArchivos() {
        selectedFiles.innerHTML = "";

        const files = obtenerArchivosSeleccionados();

        files.forEach(function (file) {
            const li = document.createElement("li");
            li.innerHTML = `
                <i class="bi bi-paperclip me-1"></i>
                ${limpiar(file.name)}
                <span class="text-muted">(${bytesToHuman(file.size)})</span>
            `;
            selectedFiles.appendChild(li);
        });
    }

    function validarArchivos() {
        const files = obtenerArchivosSeleccionados();
        let total = 0;

        for (const file of files) {
            const ext = extensionArchivo(file.name);

            if (!ALLOWED_EXTENSIONS.includes(ext)) {
                return `El archivo "${file.name}" tiene una extensión no permitida.`;
            }

            total += file.size;
        }

        if (total > MAX_TOTAL_BYTES) {
            return `El tamaño total de archivos es ${bytesToHuman(total)}. El máximo permitido es 2 GB.`;
        }

        return null;
    }

    function actualizarContadorDescripcion() {
        const length = descripcionCorta.value.length;
        descripcionCounter.textContent = `${length}/${MAX_DESCRIPCION_CORTA}`;

        if (length > MAX_DESCRIPCION_CORTA) {
            descripcionCounter.classList.remove("ok");
            descripcionCounter.classList.add("bad");
        } else {
            descripcionCounter.classList.add("ok");
            descripcionCounter.classList.remove("bad");
        }
    }

    function crearInputRecurso() {
        const wrapper = document.createElement("div");
        wrapper.className = "resource-row";

        wrapper.innerHTML = `
            <div class="d-flex justify-content-between align-items-center gap-2 mb-2">
                <label class="form-label fw-bold mb-0">Archivo de recurso</label>

                <button type="button" class="btn btn-sm btn-outline-danger rounded-pill remove-resource">
                    <i class="bi bi-x-circle me-1"></i>
                    Quitar
                </button>
            </div>

            <input
                class="form-control resource-input"
                type="file"
                name="recursos"
                accept=".pdf,.jpg,.jpeg,.png,.gif,.webp,.mp4,.webm,.mp3,.wav,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt"
            >

            <div class="small-help">
                Selecciona un archivo adicional para este material.
            </div>
        `;

        resourcesContainer.appendChild(wrapper);

        wrapper.querySelector(".remove-resource").addEventListener("click", function () {
            wrapper.remove();
            actualizarListaArchivos();
        });

        wrapper.querySelector(".resource-input").addEventListener("change", function () {
            actualizarListaArchivos();
        });
    }

    function validarCamposLargos() {
        const campos = [
            ["Introducción", "introduccion", 20],
            ["Objetivo", "objetivo", 20],
            ["Metodología de trabajo", "metodologia_trabajo", 20],
            ["Detalles del material", "detalles_material", 20],
            ["Referencias bibliográficas", "referencias_bibliograficas", 10],
            ["Conclusión del material", "conclusion", 20]
        ];

        for (const [etiqueta, nombre, minimo] of campos) {
            const input = document.querySelector(`[name='${nombre}']`);
            const value = input.value.trim();

            if (value.length < minimo) {
                return `${etiqueta} debe tener al menos ${minimo} caracteres.`;
            }
        }

        return null;
    }

    function validarAlumnosSeleccionados() {
        if (alcance.value !== "ALUMNOS_SELECCIONADOS") {
            return null;
        }

        const seleccionados = document.querySelectorAll("input[name='alumnos']:checked");

        if (seleccionados.length === 0) {
            return "Selecciona al menos un alumno para el alcance individual.";
        }

        return null;
    }

    function validarFormulario(event) {
        limpiarError();

        const titulo = document.querySelector("[name='titulo']").value.trim();
        const descripcion = descripcionCorta.value.trim();
        const descripcionRecurso = document.querySelector("[name='descripcion_recurso']").value.trim();
        const textoAlt = document.querySelector("[name='texto_alternativo']").value.trim();

        if (!titulo) {
            event.preventDefault();
            mostrarError("El título del material es obligatorio.");
            return;
        }

        if (titulo.length > MAX_TITULO) {
            event.preventDefault();
            mostrarError("El título no puede superar los 200 caracteres.");
            return;
        }

        if (descripcion.length > MAX_DESCRIPCION_CORTA) {
            event.preventDefault();
            mostrarError("La descripción corta no puede superar los 500 caracteres.");
            return;
        }

        if (descripcionRecurso.length > MAX_DESCRIPCION_RECURSO) {
            event.preventDefault();
            mostrarError("La descripción general de recursos no puede superar los 500 caracteres.");
            return;
        }

        if (textoAlt.length > MAX_TEXTO_ALT) {
            event.preventDefault();
            mostrarError("El texto alternativo no puede superar los 300 caracteres.");
            return;
        }

        const errorCampos = validarCamposLargos();

        if (errorCampos) {
            event.preventDefault();
            mostrarError(errorCampos);
            return;
        }

        const errorAlumnos = validarAlumnosSeleccionados();

        if (errorAlumnos) {
            event.preventDefault();
            mostrarError(errorAlumnos);
            return;
        }

        const errorArchivos = validarArchivos();

        if (errorArchivos) {
            event.preventDefault();
            mostrarError(errorArchivos);
        }
    }

    document.getElementById("previewButton").addEventListener("click", function () {
        limpiarError();

        const titulo = document.querySelector("[name='titulo']").value || "Vista previa";

        const campos = [
            ["Introducción", "introduccion"],
            ["Objetivo", "objetivo"],
            ["Metodología de trabajo", "metodologia_trabajo"],
            ["Detalles del material", "detalles_material"],
            ["Referencias bibliográficas", "referencias_bibliograficas"],
            ["Conclusión", "conclusion"]
        ];

        let html = `<h3 class="fw-bold mb-3">${limpiar(titulo)}</h3>`;

        campos.forEach(function ([label, name]) {
            const value = document.querySelector(`[name='${name}']`).value;

            html += `
                <div class="preview-section">
                    <h5>${label}</h5>
                    <p>${limpiar(value || "Sin contenido")}</p>
                </div>
            `;
        });

        preview.innerHTML = html;
        preview.hidden = false;
        preview.scrollIntoView({ behavior: "smooth" });
    });

    addResource.addEventListener("click", crearInputRecurso);

    document.querySelectorAll(".resource-input").forEach(function (input) {
        input.addEventListener("change", actualizarListaArchivos);
    });

    document.getElementById("portada").addEventListener("change", actualizarListaArchivos);

    descripcionCorta.addEventListener("input", actualizarContadorDescripcion);

    alcance.addEventListener("change", actualizarAlumnos);

    form.addEventListener("submit", validarFormulario);

    actualizarAlumnos();
    actualizarContadorDescripcion();
</script>

</body>
</html>
````

## File: LMS-main/templates/profesor/dashboard.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Profesor | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}
        .sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}
        .brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}
        .nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}
        .topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}
        .content{padding:30px}
        .stat-card{border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);position:relative;overflow:hidden}
        .stat-card:after{content:"";position:absolute;width:96px;height:96px;right:-28px;top:-28px;border-radius:50%;background:#eaf1f9}
        .stat-number{font-size:38px;font-weight:800;color:#0757a6}
        .card-box{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08)}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        .table th{background:#f8fafc}.badge{border-radius:999px}
        .flash-message{border-radius:14px;padding:12px 16px;margin-bottom:12px;font-weight:700}
        .success{background:#dcfce7;color:#166534}.danger,.error{background:#fee2e2;color:#991b1b}.warning{background:#fef3c7;color:#92400e}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand">
            <div class="brand-icon"><i class="bi bi-person-workspace"></i></div>
            <div><strong>LMS UPQ</strong><br><small>Profesor</small></div>
        </div>

        <nav>
            <a class="nav-link active" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>

        <div class="sidebar-footer">
            <p class="mb-1">{{ current_user.nombre_completo }}</p>
            <small>{{ current_user.correo }}</small><br>
            <a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}">
                <i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión
            </a>
        </div>
    </aside>

    <main class="main">
        <header class="topbar">
            <div>
                <strong>Panel del profesor</strong><br>
                <small class="text-muted">Plataforma LMS UPQ</small>
            </div>
        </header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="flash-message {{ category }}">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold mb-1">Panel del profesor</h1>
                    <p class="text-muted mb-0">Resumen de clases asignadas y materiales educativos.</p>
                </div>

                <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('profesor.clases') }}">
                    <i class="bi bi-easel2 me-1"></i>Ir a mis clases
                </a>
            </div>

            <div class="row g-4 mb-4">
                <div class="col-md-3">
                    <div class="card stat-card p-4">
                        <i class="bi bi-easel2 fs-3 text-primary"></i>
                        <div class="stat-number">{{ clases|length }}</div>
                        <strong>Clases asignadas</strong>
                    </div>
                </div>

                <div class="col-md-3">
                    <div class="card stat-card p-4">
                        <i class="bi bi-journal-richtext fs-3 text-primary"></i>
                        <div class="stat-number">{{ materiales }}</div>
                        <strong>Materiales creados</strong>
                    </div>
                </div>

                <div class="col-md-3">
                    <div class="card stat-card p-4">
                        <i class="bi bi-cloud-check fs-3 text-primary"></i>
                        <div class="stat-number">{{ publicados }}</div>
                        <strong>Materiales publicados</strong>
                    </div>
                </div>

                <div class="col-md-3">
                    <div class="card stat-card p-4">
                        <i class="bi bi-people fs-3 text-primary"></i>
                        <div class="stat-number">{{ compartidos_conmigo }}</div>
                        <strong>Compartidos conmigo</strong>
                    </div>
                </div>
            </div>

            <div class="card card-box p-4">
                <h4 class="fw-bold mb-3">Mis clases</h4>

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Código</th>
                                <th>Materia</th>
                                <th>Periodo</th>
                                <th>Grupo</th>
                                <th>Estado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody>
                            {% for clase in clases %}
                                <tr>
                                    <td><strong class="text-primary">{{ clase.codigo_clase }}</strong></td>
                                    <td>{{ clase.materia.nombre }}</td>
                                    <td>{{ clase.periodo.nombre }}</td>
                                    <td>{{ clase.nombre_grupo }}</td>
                                    <td>
                                        {% if clase.activa %}
                                            <span class="badge text-bg-success">Activa</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Inactiva</span>
                                        {% endif %}
                                    </td>
                                    <td>
                                        <a class="btn btn-sm btn-outline-primary" href="{{ url_for('profesor.detalle_clase', clase_id=clase.id) }}">
                                            <i class="bi bi-eye"></i> Ver
                                        </a>
                                    </td>
                                </tr>
                            {% else %}
                                <tr>
                                    <td colspan="6" class="text-center text-muted py-4">No tienes clases asignadas.</td>
                                </tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.querySelectorAll(".stat-number").forEach((item) => {
        const finalValue = Number(item.textContent.trim());
        if (Number.isNaN(finalValue)) return;

        let value = 0;
        const step = Math.max(1, Math.ceil(finalValue / 25));

        const timer = setInterval(() => {
            value += step;
            if (value >= finalValue) {
                value = finalValue;
                clearInterval(timer);
            }
            item.textContent = value;
        }, 18);
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/profesor/detalle_clase.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Detalle de clase | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .card-box{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08)}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        .table th{background:#f8fafc}.badge{border-radius:999px}
        .unidad-card{border:1px solid #dce6f3;border-radius:16px;padding:18px;background:#f8fafc;margin-bottom:12px}
        .unidad-card:hover{background:#eef6ff}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon"><i class="bi bi-person-workspace"></i></div><div><strong>LMS UPQ</strong><br><small>Profesor</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link active" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>{{ clase.materia.nombre }}</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold">{{ clase.materia.nombre }}</h1>
                    <p class="text-muted mb-0">{{ clase.codigo_clase }} | Grupo {{ clase.nombre_grupo }} | {{ clase.periodo.nombre }}</p>
                </div>
            </div>

            {% if clase.descripcion %}
                <div class="card card-box p-4 mb-4">
                    <h4 class="fw-bold">Descripción</h4>
                    <p class="mb-0">{{ clase.descripcion }}</p>
                </div>
            {% endif %}

            <div class="card card-box p-4 mb-4">
                <h4 class="fw-bold mb-3">Alumnos inscritos</h4>

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Matrícula</th>
                                <th>Alumno</th>
                                <th>Carrera</th>
                                <th>Cuatrimestre</th>
                                <th>Estado</th>
                            </tr>
                        </thead>

                        <tbody>
                            {% for inscripcion in inscripciones %}
                                <tr>
                                    <td><strong>{{ inscripcion.alumno.matricula }}</strong></td>
                                    <td>{{ inscripcion.alumno.usuario.nombre_completo }}</td>
                                    <td>{{ inscripcion.alumno.carrera.nombre }}</td>
                                    <td>{{ inscripcion.alumno.cuatrimestre }}</td>
                                    <td>
                                        {% if inscripcion.estado == "ACTIVO" %}
                                            <span class="badge text-bg-success">Activo</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">{{ inscripcion.estado }}</span>
                                        {% endif %}
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="5" class="text-center text-muted py-4">No hay alumnos inscritos.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>

            <div class="card card-box p-4">
                <div class="d-flex justify-content-between align-items-center mb-3 flex-wrap gap-3">
                    <div>
                        <h4 class="fw-bold mb-1">Unidades</h4>
                        <p class="text-muted mb-0">Cada unidad puede contener varios materiales educativos.</p>
                    </div>

                    <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('profesor.formulario_unidad', clase_id=clase.id) }}">
                        <i class="bi bi-plus-circle me-1"></i>Nueva unidad
                    </a>
                </div>

                {% for unidad in unidades %}
                    <div class="unidad-card d-flex justify-content-between align-items-center">
                        <a class="text-decoration-none text-dark flex-grow-1" href="{{ url_for('profesor.detalle_unidad', unidad_id=unidad.id) }}">
                            <h5 class="fw-bold mb-1">{{ unidad.titulo }}</h5>
                            <p class="text-muted mb-0">{{ unidad.materiales|length }} material(es)</p>
                        </a>

                        <div class="d-flex align-items-center gap-3">
                            {% if unidad.activa %}
                                <span class="badge text-bg-success">Activa</span>
                            {% else %}
                                <span class="badge text-bg-secondary">Inactiva</span>
                            {% endif %}

                            <a class="btn btn-sm btn-outline-secondary" href="{{ url_for('profesor.formulario_unidad', unidad_id=unidad.id) }}">
                                <i class="bi bi-pencil-square"></i>
                            </a>

                            <a class="btn btn-sm btn-outline-primary" href="{{ url_for('profesor.detalle_unidad', unidad_id=unidad.id) }}">
                                <i class="bi bi-chevron-right"></i>
                            </a>
                        </div>
                    </div>
                {% else %}
                    <p class="text-muted mb-0">Todavía no hay unidades para esta clase.</p>
                {% endfor %}
            </div>
        </section>
    </main>
</div>
</body>
</html>
````

## File: LMS-main/templates/profesor/detalle_material.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>{{ material.titulo }} | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .card-box{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08)}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        .badge{border-radius:999px}.material-section{border-left:5px solid #0b5cad;background:white;border-radius:18px;box-shadow:0 12px 30px rgba(15,23,42,.06);padding:24px;margin-bottom:18px}
        .resource-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:22px}
        .resource-image{max-width:100%;border-radius:16px;margin:12px 0}.resource-media{width:100%;margin:12px 0}
        .compartido-banner{background:#fff8e6;border:1px solid #ffe3a3;border-radius:16px;padding:14px 18px;margin-bottom:20px;display:flex;align-items:center;gap:12px}
        .compartido-banner i{font-size:22px;color:#b8860b}
        form{display:inline}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon"><i class="bi bi-person-workspace"></i></div><div><strong>LMS UPQ</strong><br><small>Profesor</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link active" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>{{ material.titulo }}</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            {% if not es_dueno %}
                <div class="compartido-banner">
                    <i class="bi bi-people-fill"></i>
                    <div>
                        <strong>Material compartido contigo</strong><br>
                        <span class="text-muted">Creado por {{ material.profesor.usuario.nombre_completo }}. Puedes verlo y usarlo, pero solo el autor puede editarlo, publicarlo o archivarlo.</span>
                    </div>
                </div>
            {% endif %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold">{{ material.titulo }}</h1>
                    <p class="text-muted mb-0">{{ material.unidad.clase.materia.nombre }} - Grupo {{ material.unidad.clase.nombre_grupo }} · Unidad: {{ material.unidad.titulo }}</p>
                </div>

                <div class="d-flex gap-2 flex-wrap">
                    {% if es_dueno %}
                        <a class="btn btn-outline-primary rounded-pill px-4" href="{{ url_for('profesor.editar_material', material_id=material.id) }}">
                            <i class="bi bi-pencil-square me-1"></i>Editar
                        </a>
                        <a class="btn btn-outline-success rounded-pill px-4" href="{{ url_for('profesor.compartir_material', material_id=material.id) }}">
                            <i class="bi bi-people me-1"></i>Compartir
                        </a>
                    {% endif %}
                    <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('profesor.detalle_unidad', unidad_id=material.unidad_id) }}">Volver a la unidad</a>
                </div>
            </div>

            <div class="card card-box p-4 mb-4">
                <p><strong>Estado:</strong>
                    {% if material.estado == "PUBLICADO" %}
                        <span class="badge text-bg-success">Publicado</span>
                    {% elif material.estado == "BORRADOR" %}
                        <span class="badge text-bg-warning">Borrador</span>
                    {% else %}
                        <span class="badge text-bg-danger">Archivado</span>
                    {% endif %}
                </p>

                <p><strong>Alcance:</strong> {{ "Toda la clase" if material.alcance == "TODA_LA_CLASE" else "Alumnos seleccionados" }}</p>
                <p><strong>Descarga:</strong> {{ "Permitida" if material.permite_descarga else "No permitida" }}</p>

                {% if material.descripcion_corta %}
                    <p><strong>Descripción:</strong> {{ material.descripcion_corta }}</p>
                {% endif %}

                {% if material.fecha_publicacion %}
                    <p class="mb-0"><strong>Fecha de publicación:</strong> {{ material.fecha_publicacion.strftime('%d/%m/%Y %H:%M') }}</p>
                {% endif %}

                {% if es_dueno and material.colaboradores %}
                    <hr>
                    <p class="mb-0">
                        <strong>Compartido con:</strong>
                        {% for colaborador in material.colaboradores %}
                            <span class="badge text-bg-info">{{ colaborador.profesor.usuario.nombre_completo }}</span>
                        {% endfor %}
                    </p>
                {% endif %}
            </div>

            {% if es_dueno %}
                <div class="d-flex gap-2 flex-wrap mb-4">
                    {% if material.estado != "PUBLICADO" %}
                        <form method="post" action="{{ url_for('profesor.publicar_material', material_id=material.id) }}" onsubmit="return confirm('¿Deseas publicar este material?')">
                            <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                            <button class="btn btn-success rounded-pill px-4" type="submit"><i class="bi bi-cloud-check me-1"></i>Publicar</button>
                        </form>
                    {% endif %}

                    {% if material.estado != "ARCHIVADO" %}
                        <form method="post" action="{{ url_for('profesor.archivar_material', material_id=material.id) }}" onsubmit="return confirm('¿Deseas archivar este material?')">
                            <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                            <button class="btn btn-outline-danger rounded-pill px-4" type="submit"><i class="bi bi-archive me-1"></i>Archivar</button>
                        </form>
                    {% endif %}
                </div>
            {% endif %}

            {% for label, value in [
                ("Introducción", material.introduccion),
                ("Objetivo", material.objetivo),
                ("Metodología de trabajo", material.metodologia_trabajo),
                ("Detalles del material", material.detalles_material),
                ("Referencias bibliográficas", material.referencias_bibliograficas),
                ("Conclusión del material", material.conclusion)
            ] %}
                <section class="material-section">
                    <h4 class="fw-bold">{{ label }}</h4>
                    <p class="mb-0">{{ value }}</p>
                </section>
            {% endfor %}

            <h3 class="fw-bold mt-4 mb-3">Recursos del material</h3>

            {% if material.recursos %}
                <div class="row g-4">
                    {% for recurso in material.recursos %}
                        <div class="col-lg-6">
                            <article class="resource-card">
                                <h5 class="fw-bold">{{ recurso.nombre_original }}</h5>
                                <p><strong>Tipo:</strong> {{ recurso.tipo }}</p>

                                {% if recurso.descripcion %}
                                    <p>{{ recurso.descripcion }}</p>
                                {% endif %}

                                {% if recurso.tipo == "ENLACE" %}
                                    <a href="{{ recurso.ubicacion }}" target="_blank" rel="noopener" class="btn btn-outline-primary rounded-pill">
                                        Abrir enlace
                                    </a>
                                {% else %}
                                    {% set archivo_url = url_for('profesor.archivo', filename=recurso.ubicacion) %}

                                    {% if recurso.tipo == "IMAGEN" %}
                                        <img src="{{ archivo_url }}" alt="{{ recurso.texto_alternativo or recurso.nombre_original }}" class="resource-image">
                                    {% elif recurso.tipo == "VIDEO" %}
                                        <video controls class="resource-media">
                                            <source src="{{ archivo_url }}" type="{{ recurso.mime_type or 'video/mp4' }}">
                                        </video>
                                    {% elif recurso.tipo == "AUDIO" %}
                                        <audio controls class="resource-media">
                                            <source src="{{ archivo_url }}" type="{{ recurso.mime_type or 'audio/mpeg' }}">
                                        </audio>
                                    {% endif %}

                                    <a href="{{ archivo_url }}" target="_blank" class="btn btn-outline-primary rounded-pill">
                                        Abrir recurso
                                    </a>
                                {% endif %}
                            </article>
                        </div>
                    {% endfor %}
                </div>
            {% else %}
                <div class="card card-box p-4">
                    <p class="mb-0 text-muted">Este material todavía no tiene recursos adjuntos.</p>
                </div>
            {% endif %}
        </section>
    </main>
</div>
</body>
</html>
````

## File: LMS-main/templates/profesor/detalle_unidad.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>{{ unidad.titulo }} | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .card-box{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08)}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        .table th{background:#f8fafc}.badge{border-radius:999px}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon"><i class="bi bi-person-workspace"></i></div><div><strong>LMS UPQ</strong><br><small>Profesor</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link active" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>{{ unidad.titulo }}</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold mb-1">{{ unidad.titulo }}</h1>
                    <p class="text-muted mb-0">{{ unidad.clase.materia.nombre }} - Grupo {{ unidad.clase.nombre_grupo }}</p>
                </div>

                <div class="d-flex gap-2 flex-wrap">
                    <a class="btn btn-primary rounded-pill px-4" href="{{ url_for('profesor.crear_material', unidad_id=unidad.id) }}">
                        <i class="bi bi-plus-circle me-1"></i>Crear material
                    </a>
                    <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('profesor.detalle_clase', clase_id=unidad.clase_id) }}">
                        <i class="bi bi-arrow-left me-1"></i>Volver a la clase
                    </a>
                </div>
            </div>

            {% if unidad.descripcion %}
                <div class="card card-box p-4 mb-4">
                    <h4 class="fw-bold">Descripción de la unidad</h4>
                    <p class="mb-0">{{ unidad.descripcion }}</p>
                </div>
            {% endif %}

            <div class="card card-box p-4">
                <h4 class="fw-bold mb-3">Materiales de esta unidad</h4>

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Título</th>
                                <th>Estado</th>
                                <th>Alcance</th>
                                <th>Actualizado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody>
                            {% for material in materiales %}
                                <tr>
                                    <td><strong>{{ material.titulo }}</strong></td>
                                    <td>
                                        {% if material.estado == "PUBLICADO" %}
                                            <span class="badge text-bg-success">Publicado</span>
                                        {% elif material.estado == "BORRADOR" %}
                                            <span class="badge text-bg-warning">Borrador</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Archivado</span>
                                        {% endif %}
                                    </td>
                                    <td>{{ "Toda la clase" if material.alcance == "TODA_LA_CLASE" else "Alumnos seleccionados" }}</td>
                                    <td>{{ material.actualizado_en.strftime('%d/%m/%Y %H:%M') if material.actualizado_en else "-" }}</td>
                                    <td>
                                        <a class="btn btn-sm btn-outline-primary" href="{{ url_for('profesor.detalle_material', material_id=material.id) }}"><i class="bi bi-eye"></i></a>
                                        <a class="btn btn-sm btn-outline-secondary" href="{{ url_for('profesor.editar_material', material_id=material.id) }}"><i class="bi bi-pencil-square"></i></a>
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="5" class="text-center text-muted py-4">Esta unidad todavía no tiene materiales.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>
</body>
</html>
````

## File: LMS-main/templates/profesor/editar_material.html
````html
{% set alumnos_seleccionados = material.alumnos_asignados|map(attribute='alumno_id')|list %}
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Editar material | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .context-banner{background:#eef6ff;border:1px solid #cfe6fb;border-radius:16px;padding:16px 20px;margin-bottom:22px;display:flex;align-items:center;gap:14px}
        .context-banner i{font-size:24px;color:#0b5cad}
        .form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px}
        .form-control,.form-select{border-radius:12px;padding:12px}.btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        .usk-section{border-left:5px solid #0b5cad;background:#f8fafc;border-radius:16px;padding:18px}
        .student-box{background:#f8fafc;border:1px solid #dce6f3;border-radius:14px;padding:12px;margin-bottom:8px}
        .resource-current{border:1px solid #dce6f3;border-radius:14px;background:#f8fafc;padding:12px}
        .preview-section{border-bottom:1px solid #e5edf7;padding-bottom:14px;margin-bottom:14px}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon"><i class="bi bi-person-workspace"></i></div><div><strong>LMS UPQ</strong><br><small>Profesor</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link active" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Editar material</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="mb-4">
                <h1 class="fw-bold">Editar material educativo</h1>
                <p class="text-muted">Modifica el contenido estructurado con metodología Uskov.</p>
            </div>

            <div class="context-banner">
                <i class="bi bi-diagram-3"></i>
                <div>
                    <strong>{{ unidad.clase.materia.nombre }}</strong> · Grupo {{ unidad.clase.nombre_grupo }} · {{ unidad.clase.periodo.nombre }}<br>
                    <span class="text-muted">Unidad: {{ unidad.titulo }}</span>
                </div>
            </div>

            <form method="post" enctype="multipart/form-data" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="row g-3 mb-4">
                    <div class="col-12">
                        <label class="form-label fw-bold">Título</label>
                        <input class="form-control" name="titulo" value="{{ material.titulo or '' }}" required>
                    </div>

                    <div class="col-12">
                        <label class="form-label fw-bold">Descripción corta</label>
                        <textarea class="form-control" name="descripcion_corta" rows="3">{{ material.descripcion_corta or '' }}</textarea>
                    </div>
                </div>

                {% for label, name, rows in [
                    ("Introducción", "introduccion", 5),
                    ("Objetivo", "objetivo", 5),
                    ("Metodología de trabajo", "metodologia_trabajo", 5),
                    ("Detalles del material", "detalles_material", 6),
                    ("Referencias bibliográficas", "referencias_bibliograficas", 5),
                    ("Conclusión del material", "conclusion", 5)
                ] %}
                    <div class="usk-section mb-3">
                        <label class="form-label fw-bold">{{ label }}</label>
                        <textarea class="form-control" name="{{ name }}" rows="{{ rows }}" required>{{ material[name] if material[name] else '' }}</textarea>
                    </div>
                {% endfor %}

                {% if material.portada_ruta %}
                    <div class="resource-current mb-3">
                        <strong>Portada actual:</strong> {{ material.portada_ruta }}
                    </div>
                {% endif %}

                {% if material.recursos %}
                    <div class="resource-current mb-3">
                        <strong>Recursos actuales:</strong>
                        <ul class="mb-0 mt-2">
                            {% for recurso in material.recursos %}
                                <li>{{ recurso.tipo }} - {{ recurso.nombre_original }}</li>
                            {% endfor %}
                        </ul>
                    </div>
                {% endif %}

                <div class="row g-3 mb-4">
                    <div class="col-md-6">
                        <label class="form-label fw-bold">Cambiar portada</label>
                        <input class="form-control" type="file" name="portada" accept=".jpg,.jpeg,.png,.webp">
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Agregar nuevos recursos</label>
                        <input class="form-control" type="file" name="recursos" multiple accept=".pdf,.jpg,.jpeg,.png,.webp,.mp4,.webm,.mp3,.wav,.doc,.docx,.ppt,.pptx">
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Descripción de nuevos recursos</label>
                        <textarea class="form-control" name="descripcion_recurso" rows="3"></textarea>
                    </div>

                    <div class="col-md-6">
                        <label class="form-label fw-bold">Texto alternativo para imágenes nuevas</label>
                        <input class="form-control" name="texto_alternativo">
                    </div>
                </div>

                <div class="row g-3 mb-4">
                    <div class="col-md-6">
                        <label class="form-label fw-bold">Alcance</label>
                        <select class="form-select" name="alcance" id="alcance">
                            <option value="TODA_LA_CLASE" {% if material.alcance == "TODA_LA_CLASE" %}selected{% endif %}>Toda la clase</option>
                            <option value="ALUMNOS_SELECCIONADOS" {% if material.alcance == "ALUMNOS_SELECCIONADOS" %}selected{% endif %}>Alumnos seleccionados</option>
                        </select>
                    </div>

                    <div class="col-md-6 d-flex align-items-end">
                        <div class="form-check form-switch">
                            <input class="form-check-input" type="checkbox" name="permite_descarga" id="permite_descarga" {% if material.permite_descarga %}checked{% endif %}>
                            <label class="form-check-label fw-bold" for="permite_descarga">Permitir descarga de archivos</label>
                        </div>
                    </div>
                </div>

                <div class="mb-4" id="alumnosBox" hidden>
                    <h5 class="fw-bold">Seleccionar alumnos</h5>

                    {% if alumnos %}
                        {% for alumno in alumnos %}
                            <label class="student-box d-flex gap-3 align-items-center">
                                <input class="form-check-input" type="checkbox" name="alumnos" value="{{ alumno.id }}" {% if alumno.id in alumnos_seleccionados %}checked{% endif %}>
                                <span><strong>{{ alumno.usuario.nombre_completo }}</strong><br><small class="text-muted">{{ alumno.matricula }}</small></span>
                            </label>
                        {% endfor %}
                    {% else %}
                        <p class="text-muted">No hay alumnos activos inscritos en esta clase.</p>
                    {% endif %}
                </div>

                <div class="d-flex gap-2 flex-wrap">
                    <button type="submit" name="accion" value="borrador" class="btn btn-outline-primary rounded-pill px-4">Guardar borrador</button>
                    <button type="button" class="btn btn-outline-secondary rounded-pill px-4" id="previewButton">Vista previa</button>
                    <button type="submit" name="accion" value="publicar" class="btn btn-primary rounded-pill px-4">Publicar</button>
                    <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('profesor.detalle_material', material_id=material.id) }}">Cancelar</a>
                </div>
            </form>

            <section class="form-card mt-4" id="preview" hidden></section>
        </section>
    </main>
</div>

<script>
    const alcance = document.getElementById("alcance");
    const alumnosBox = document.getElementById("alumnosBox");
    const preview = document.getElementById("preview");

    function actualizarAlumnos() {
        alumnosBox.hidden = alcance.value !== "ALUMNOS_SELECCIONADOS";
    }

    function limpiar(texto) {
        return String(texto || "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;")
            .replaceAll("\n", "<br>");
    }

    document.getElementById("previewButton").addEventListener("click", function () {
        const titulo = document.querySelector("[name='titulo']").value || "Vista previa";
        const campos = [
            ["Introducción", "introduccion"],
            ["Objetivo", "objetivo"],
            ["Metodología de trabajo", "metodologia_trabajo"],
            ["Detalles del material", "detalles_material"],
            ["Referencias bibliográficas", "referencias_bibliograficas"],
            ["Conclusión", "conclusion"]
        ];

        let html = `<h3 class="fw-bold mb-3">${limpiar(titulo)}</h3>`;

        campos.forEach(([label, name]) => {
            const value = document.querySelector(`[name='${name}']`).value;
            html += `<div class="preview-section"><h5>${label}</h5><p>${limpiar(value || "Sin contenido")}</p></div>`;
        });

        preview.innerHTML = html;
        preview.hidden = false;
        preview.scrollIntoView({behavior:"smooth"});
    });

    alcance.addEventListener("change", actualizarAlumnos);
    actualizarAlumnos();
</script>
</body>
</html>
````

## File: LMS-main/templates/profesor/formulario_unidad.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Unidad | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .form-card{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08);padding:28px;max-width:750px}
        .form-control{border-radius:12px;padding:12px}.btn-primary{background:#0b5cad;border-color:#0b5cad}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon"><i class="bi bi-person-workspace"></i></div><div><strong>LMS UPQ</strong><br><small>Profesor</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link active" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Unidad</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <h1 class="fw-bold">{{ "Editar unidad" if unidad.id else "Nueva unidad" }}</h1>
            <p class="text-muted">{{ clase.materia.nombre }} - Grupo {{ clase.nombre_grupo }} - {{ clase.periodo.nombre }}</p>

            <form method="post" class="form-card">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">

                <div class="mb-3">
                    <label class="form-label fw-bold">Título de la unidad</label>
                    <input class="form-control" name="titulo" value="{{ unidad.titulo or '' }}" placeholder="Ejemplo: Unidad 1 - Fundamentos" required>
                </div>

                <div class="mb-3">
                    <label class="form-label fw-bold">Descripción</label>
                    <textarea class="form-control" name="descripcion" rows="4">{{ unidad.descripcion or '' }}</textarea>
                </div>

                <div class="mb-3">
                    <label class="form-label fw-bold">Orden</label>
                    <input class="form-control" type="number" min="1" name="orden" value="{{ unidad.orden or 1 }}" style="max-width:150px">
                    <small class="text-muted">Define el orden en que aparece la unidad dentro de la clase.</small>
                </div>

                <div class="form-check form-switch mb-4">
                    <input class="form-check-input" type="checkbox" name="activa" id="activa" {% if unidad.activa or not unidad.id %}checked{% endif %}>
                    <label class="form-check-label fw-bold" for="activa">Unidad activa</label>
                </div>

                <button class="btn btn-primary rounded-pill px-4" type="submit"><i class="bi bi-save me-1"></i>Guardar</button>
                <a class="btn btn-outline-secondary rounded-pill px-4" href="{{ url_for('profesor.detalle_clase', clase_id=clase.id) }}">Cancelar</a>
            </form>
        </section>
    </main>
</div>
</body>
</html>
````

## File: LMS-main/templates/profesor/materiales_compartidos.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Compartidos conmigo | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .card-box{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08)}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        .table th{background:#f8fafc}.badge{border-radius:999px}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon"><i class="bi bi-person-workspace"></i></div><div><strong>LMS UPQ</strong><br><small>Profesor</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link active" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Compartidos conmigo</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="mb-4">
                <h1 class="fw-bold">Materiales compartidos conmigo</h1>
                <p class="text-muted mb-0">Materiales creados por otros profesores que te autorizaron a verlos y usarlos.</p>
            </div>

            <div class="card card-box p-4">
                <input id="buscarTabla" class="form-control rounded-pill mb-3" placeholder="Buscar material o profesor...">

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Título</th>
                                <th>Creado por</th>
                                <th>Clase / Unidad</th>
                                <th>Estado</th>
                                <th>Autorizado el</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody id="tablaDatos">
                            {% for autorizacion in autorizaciones %}
                                {% set material = autorizacion.material %}
                                <tr>
                                    <td><strong>{{ material.titulo }}</strong></td>
                                    <td>{{ material.profesor.usuario.nombre_completo }}</td>
                                    <td>{{ material.unidad.clase.materia.nombre }} - {{ material.unidad.clase.nombre_grupo }} · {{ material.unidad.titulo }}</td>
                                    <td>
                                        {% if material.estado == "PUBLICADO" %}
                                            <span class="badge text-bg-success">Publicado</span>
                                        {% elif material.estado == "BORRADOR" %}
                                            <span class="badge text-bg-warning">Borrador</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Archivado</span>
                                        {% endif %}
                                    </td>
                                    <td>{{ autorizacion.autorizado_en.strftime('%d/%m/%Y %H:%M') if autorizacion.autorizado_en else "-" }}</td>
                                    <td>
                                        <a class="btn btn-sm btn-outline-primary" href="{{ url_for('profesor.detalle_material', material_id=material.id) }}">
                                            <i class="bi bi-eye me-1"></i>Ver
                                        </a>
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="6" class="text-center text-muted py-4">Todavía ningún profesor te ha compartido un material.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.getElementById("buscarTabla").addEventListener("input", function () {
        const value = this.value.toLowerCase();
        document.querySelectorAll("#tablaDatos tr").forEach(row => {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/profesor/materiales.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Materiales | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css" rel="stylesheet">

    <style>
        body{background:#f4f7fb;font-family:Arial,Helvetica,sans-serif;color:#172033}
        .layout{display:flex;min-height:100vh}.sidebar{width:280px;background:linear-gradient(180deg,#063c78,#0b5cad);color:white;position:fixed;top:0;bottom:0;left:0;padding:24px 18px;display:flex;flex-direction:column}
        .brand{display:flex;align-items:center;gap:12px;margin-bottom:30px}.brand-icon{width:48px;height:48px;background:white;color:#0b5cad;border-radius:14px;display:grid;place-items:center;font-weight:800}
        .nav-link{color:white;border-radius:12px;padding:12px 14px;margin-bottom:8px;font-weight:600}.nav-link:hover,.nav-link.active{background:rgba(255,255,255,.16);color:white}
        .sidebar-footer{margin-top:auto;font-size:14px;color:#d9ecff}.logout{color:white;text-decoration:none;font-weight:700}
        .main{margin-left:280px;width:calc(100% - 280px)}.topbar{height:72px;background:white;border-bottom:1px solid #dce6f3;display:flex;align-items:center;padding:0 28px}.content{padding:30px}
        .card-box{background:white;border:0;border-radius:22px;box-shadow:0 12px 30px rgba(15,23,42,.08)}
        .btn-primary{background:#0b5cad;border-color:#0b5cad}.btn-primary:hover{background:#063c78;border-color:#063c78}
        .table th{background:#f8fafc}.badge{border-radius:999px}
        form{display:inline}
        @media(max-width:900px){.sidebar{position:relative;width:100%}.layout{display:block}.main{margin-left:0;width:100%}}
    </style>
</head>

<body>
<div class="layout">
    <aside class="sidebar">
        <div class="brand"><div class="brand-icon"><i class="bi bi-person-workspace"></i></div><div><strong>LMS UPQ</strong><br><small>Profesor</small></div></div>
        <nav>
            <a class="nav-link" href="{{ url_for('profesor.dashboard') }}"><i class="bi bi-speedometer2 me-2"></i>Dashboard</a>
            <a class="nav-link" href="{{ url_for('profesor.clases') }}"><i class="bi bi-easel2 me-2"></i>Mis clases</a>
            <a class="nav-link active" href="{{ url_for('profesor.materiales') }}"><i class="bi bi-journal-richtext me-2"></i>Materiales</a>
            <a class="nav-link" href="{{ url_for('profesor.materiales_compartidos') }}"><i class="bi bi-people me-2"></i>Compartidos conmigo</a>
        </nav>
        <div class="sidebar-footer"><p class="mb-1">{{ current_user.nombre_completo }}</p><small>{{ current_user.correo }}</small><br><a class="logout mt-3 d-inline-block" href="{{ url_for('auth.logout') }}"><i class="bi bi-box-arrow-right me-1"></i>Cerrar sesión</a></div>
    </aside>

    <main class="main">
        <header class="topbar"><strong>Materiales</strong></header>

        <section class="content">
            {% with messages = get_flashed_messages(with_categories=true) %}
                {% for category, message in messages %}
                    <div class="alert alert-{{ 'danger' if category in ['danger','error'] else category }} rounded-4 fw-bold">{{ message }}</div>
                {% endfor %}
            {% endwith %}

            <div class="d-flex justify-content-between align-items-center mb-4 flex-wrap gap-3">
                <div>
                    <h1 class="fw-bold">Mis materiales</h1>
                    <p class="text-muted mb-0">Materiales educativos que has creado, organizados por unidad y clase.</p>
                </div>

                <a class="btn btn-outline-primary rounded-pill px-4" href="{{ url_for('profesor.clases') }}">
                    <i class="bi bi-easel2 me-1"></i>Ir a mis clases para crear material
                </a>
            </div>

            <div class="card card-box p-4">
                <input id="buscarTabla" class="form-control rounded-pill mb-3" placeholder="Buscar material...">

                <div class="table-responsive">
                    <table class="table align-middle">
                        <thead>
                            <tr>
                                <th>Título</th>
                                <th>Clase / Unidad</th>
                                <th>Estado</th>
                                <th>Alcance</th>
                                <th>Compartido con</th>
                                <th>Actualizado</th>
                                <th>Acciones</th>
                            </tr>
                        </thead>

                        <tbody id="tablaDatos">
                            {% for material in materiales %}
                                <tr>
                                    <td><strong>{{ material.titulo }}</strong></td>
                                    <td>{{ material.unidad.clase.materia.nombre }} - {{ material.unidad.clase.nombre_grupo }} · {{ material.unidad.titulo }}</td>
                                    <td>
                                        {% if material.estado == "PUBLICADO" %}
                                            <span class="badge text-bg-success">Publicado</span>
                                        {% elif material.estado == "BORRADOR" %}
                                            <span class="badge text-bg-warning">Borrador</span>
                                        {% else %}
                                            <span class="badge text-bg-danger">Archivado</span>
                                        {% endif %}
                                    </td>
                                    <td>{{ "Toda la clase" if material.alcance == "TODA_LA_CLASE" else "Alumnos seleccionados" }}</td>
                                    <td>
                                        {% if material.colaboradores %}
                                            <span class="badge text-bg-info">{{ material.colaboradores|length }} profesor(es)</span>
                                        {% else %}
                                            <span class="text-muted">Sin compartir</span>
                                        {% endif %}
                                    </td>
                                    <td>{{ material.actualizado_en.strftime('%d/%m/%Y %H:%M') if material.actualizado_en else "-" }}</td>
                                    <td>
                                        <div class="d-flex gap-2 flex-wrap">
                                            <a class="btn btn-sm btn-outline-primary" href="{{ url_for('profesor.detalle_material', material_id=material.id) }}"><i class="bi bi-eye"></i></a>
                                            <a class="btn btn-sm btn-outline-secondary" href="{{ url_for('profesor.editar_material', material_id=material.id) }}"><i class="bi bi-pencil-square"></i></a>
                                            <a class="btn btn-sm btn-outline-success" href="{{ url_for('profesor.compartir_material', material_id=material.id) }}"><i class="bi bi-people"></i></a>

                                            {% if material.estado != "PUBLICADO" %}
                                                <form method="post" action="{{ url_for('profesor.publicar_material', material_id=material.id) }}" onsubmit="return confirm('¿Deseas publicar este material?')">
                                                    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                                                    <button class="btn btn-sm btn-outline-success" type="submit"><i class="bi bi-cloud-check"></i></button>
                                                </form>
                                            {% endif %}

                                            {% if material.estado != "ARCHIVADO" %}
                                                <form method="post" action="{{ url_for('profesor.archivar_material', material_id=material.id) }}" onsubmit="return confirm('¿Deseas archivar este material?')">
                                                    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                                                    <button class="btn btn-sm btn-outline-danger" type="submit"><i class="bi bi-archive"></i></button>
                                                </form>
                                            {% endif %}
                                        </div>
                                    </td>
                                </tr>
                            {% else %}
                                <tr><td colspan="7" class="text-center text-muted py-4">No tienes materiales registrados.</td></tr>
                            {% endfor %}
                        </tbody>
                    </table>
                </div>
            </div>
        </section>
    </main>
</div>

<script>
    document.getElementById("buscarTabla").addEventListener("input", function () {
        const value = this.value.toLowerCase();
        document.querySelectorAll("#tablaDatos tr").forEach(row => {
            row.style.display = row.textContent.toLowerCase().includes(value) ? "" : "none";
        });
    });
</script>
</body>
</html>
````

## File: LMS-main/templates/base.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}LMS UPQ{% endblock %}</title>

    {% if current_user.is_authenticated and current_user.rol and current_user.rol.nombre == "ADMINISTRADOR" %}
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/admin-layout.css') }}">
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/dashboard.css') }}">
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/usuarios.css') }}">
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/formulario_usuario.css') }}">
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/materias.css') }}">
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/formulario_materia.css') }}">
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/clases.css') }}">
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/formulario_clase.css') }}">
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/asignar_profesor.css') }}">
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/asignar_alumnos.css') }}">
    {% else %}
        <link rel="stylesheet" href="{{ url_for('static', filename='css/admin/admin-layout.css') }}">
    {% endif %}
</head>

<body>

{% set es_admin = current_user.is_authenticated and current_user.rol and current_user.rol.nombre == "ADMINISTRADOR" %}

{% if es_admin %}
    <div class="admin-shell">

        <aside class="admin-sidebar" id="adminSidebar">

            <div class="sidebar-brand">
                <div class="brand-icon">LMS</div>
                <div>
                    <strong>UPQ</strong>
                    <span>Administración</span>
                </div>
            </div>

            <nav class="sidebar-nav">
                <a href="{{ url_for('admin.dashboard') }}" class="sidebar-link">
                    <span>📊</span>
                    Dashboard
                </a>

                <a href="{{ url_for('admin.usuarios', tipo='alumnos') }}" class="sidebar-link">
                    <span>🎓</span>
                    Alumnos
                </a>

                <a href="{{ url_for('admin.usuarios', tipo='profesores') }}" class="sidebar-link">
                    <span>👨‍🏫</span>
                    Profesores
                </a>

                <a href="{{ url_for('admin.materias') }}" class="sidebar-link">
                    <span>📚</span>
                    Materias
                </a>

                <a href="{{ url_for('admin.carreras') }}" class="sidebar-link">
                    <span>🎓</span>
                    Carreras
                </a>

                <a href="{{ url_for('admin.periodos') }}" class="sidebar-link">
                    <span>🗓️</span>
                    Periodos
                </a>

                <a href="{{ url_for('admin.clases') }}" class="sidebar-link">
                    <span>🏫</span>
                    Clases
                </a>
            </nav>

            <div class="sidebar-footer">
                <p>{{ current_user.nombre_completo }}</p>
                <small>{{ current_user.correo }}</small>

                <a href="{{ url_for('auth.logout') }}" class="logout-link">
                    Cerrar sesión
                </a>
            </div>

        </aside>

        <main class="admin-main">

            <header class="admin-topbar">
                <button type="button" class="sidebar-toggle" id="sidebarToggle">
                    ☰
                </button>

                <div>
                    <strong>Panel administrativo</strong>
                    <span>Plataforma LMS UPQ</span>
                </div>
            </header>

            <section class="admin-content">
{% else %}
    <main class="admin-content">
{% endif %}

                {% with messages = get_flashed_messages(with_categories=true) %}
                    {% if messages %}
                        <div class="flash-wrapper">
                            {% for category, message in messages %}
                                <div class="flash-message {{ category }}">
                                    {{ message }}
                                </div>
                            {% endfor %}
                        </div>
                    {% endif %}
                {% endwith %}

                {% block content %}{% endblock %}

{% if es_admin %}
            </section>

        </main>

    </div>

    <script src="{{ url_for('static', filename='js/admin/admin-layout.js') }}"></script>
    <script src="{{ url_for('static', filename='js/admin/dashboard.js') }}"></script>
    <script src="{{ url_for('static', filename='js/admin/usuarios.js') }}"></script>
    <script src="{{ url_for('static', filename='js/admin/formulario_usuario.js') }}"></script>
    <script src="{{ url_for('static', filename='js/admin/materias.js') }}"></script>
    <script src="{{ url_for('static', filename='js/admin/formulario_materia.js') }}"></script>
    <script src="{{ url_for('static', filename='js/admin/clases.js') }}"></script>
    <script src="{{ url_for('static', filename='js/admin/formulario_clase.js') }}"></script>
    <script src="{{ url_for('static', filename='js/admin/asignar_profesor.js') }}"></script>
    <script src="{{ url_for('static', filename='js/admin/asignar_alumnos.js') }}"></script>
{% else %}
    </main>
{% endif %}

</body>
</html>
````

## File: LMS-main/templates/Bienvenida.html
````html
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>Bienvenida | LMS UPQ</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <!-- Bootstrap -->
    <link
        href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css"
        rel="stylesheet"
    >

    <!-- Bootstrap Icons -->
    <link
        href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css"
        rel="stylesheet"
    >

    <style>
        :root {
            --azul-oscuro: #071d37;
            --azul-profundo: #082f68;
            --azul-medio: #0b5cad;
            --azul-claro: #5ec7f7;
            --blanco: #ffffff;
        }

        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            min-height: 100vh;
            font-family: Arial, Helvetica, sans-serif;
            background:
                radial-gradient(circle at 15% 20%, rgba(144, 224, 255, 0.85), transparent 32%),
                radial-gradient(circle at 85% 25%, rgba(66, 153, 225, 0.80), transparent 36%),
                radial-gradient(circle at 20% 85%, rgba(30, 174, 219, 0.75), transparent 34%),
                linear-gradient(135deg, #dff8ff 0%, #52c7f3 32%, #0b5cad 68%, #08245a 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            overflow: hidden;
            color: var(--blanco);
        }

        body::before {
            content: "";
            position: fixed;
            inset: 0;
            background:
                linear-gradient(180deg, rgba(255,255,255,0.15), transparent 35%),
                radial-gradient(circle at 70% 80%, rgba(3, 18, 50, 0.35), transparent 45%);
            pointer-events: none;
        }

        .welcome-wrapper {
            position: relative;
            z-index: 2;
            width: min(1100px, 92%);
            min-height: 620px;
            border-radius: 36px;
            display: flex;
            align-items: center;
            justify-content: center;
            padding: 40px;
        }

        .welcome-content {
            text-align: center;
            animation: fadeUp 1s ease both;
        }

        .welcome-title {
            font-size: clamp(4rem, 10vw, 9rem);
            font-weight: 300;
            letter-spacing: 16px;
            color: white;
            margin: 0 0 42px;
            text-shadow:
                0 8px 28px rgba(4, 20, 50, 0.35),
                0 0 35px rgba(255, 255, 255, 0.22);
            animation: titleReveal 1.25s ease both;
        }

        .role-actions {
            display: flex;
            justify-content: center;
            gap: 18px;
            flex-wrap: wrap;
            animation: fadeUp 1.3s ease both;
            animation-delay: 0.25s;
        }

        .role-btn {
            min-width: 190px;
            border-radius: 999px;
            padding: 15px 30px;
            font-size: 15px;
            font-weight: 800;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
            transition: all 0.25s ease;
            border: 1px solid rgba(255,255,255,0.45);
            backdrop-filter: blur(16px);
            box-shadow: 0 18px 38px rgba(7, 29, 55, 0.22);
        }

        .role-btn.alumno {
            background: rgba(7, 29, 55, 0.92);
            color: white;
        }

        .role-btn.profesor {
            background: rgba(255, 255, 255, 0.28);
            color: white;
        }

        .role-btn:hover {
            transform: translateY(-4px);
            color: white;
            box-shadow: 0 24px 46px rgba(7, 29, 55, 0.32);
        }

        .role-btn.alumno:hover {
            background: rgba(2, 12, 30, 0.96);
        }

        .role-btn.profesor:hover {
            background: rgba(255, 255, 255, 0.38);
        }

        .admin-access {
            position: fixed;
            right: 26px;
            bottom: 26px;
            z-index: 4;
            width: 46px;
            height: 46px;
            border-radius: 50%;
            display: grid;
            place-items: center;
            color: white;
            text-decoration: none;
            font-size: 19px;
            background: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.34);
            backdrop-filter: blur(14px);
            box-shadow: 0 14px 30px rgba(4, 20, 50, 0.25);
            transition: all 0.25s ease;
        }

        .admin-access:hover {
            color: white;
            transform: rotate(35deg) scale(1.08);
            background: rgba(255, 255, 255, 0.28);
        }

        .footer-text {
            position: fixed;
            left: 24px;
            bottom: 24px;
            z-index: 3;
            font-size: 13px;
            font-weight: 700;
            color: rgba(255, 255, 255, 0.72);
        }

        @keyframes fadeUp {
            from {
                opacity: 0;
                transform: translateY(26px);
            }

            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @keyframes titleReveal {
            from {
                opacity: 0;
                letter-spacing: 34px;
                filter: blur(10px);
                transform: scale(0.96);
            }

            to {
                opacity: 1;
                letter-spacing: 16px;
                filter: blur(0);
                transform: scale(1);
            }
        }

        @media (max-width: 768px) {
            .welcome-title {
                font-size: 4rem;
                letter-spacing: 8px;
            }

            .role-btn {
                min-width: 100%;
            }

            .welcome-wrapper {
                width: 100%;
                padding: 26px;
            }

            .footer-text {
                font-size: 11px;
                left: 18px;
                bottom: 18px;
            }

            .admin-access {
                right: 18px;
                bottom: 18px;
            }
        }
    </style>
</head>

<body>

    <main class="welcome-wrapper">

        <section class="welcome-content">

            <h1 class="welcome-title">
                Bienvenidos
            </h1>

            <div class="role-actions">

                <a
                    href="{{ url_for('auth.login_tipo', tipo_usuario='alumno') }}"
                    class="role-btn alumno"
                >
                    <i class="bi bi-mortarboard-fill"></i>
                    Alumno
                </a>

                <a
                    href="{{ url_for('auth.login_tipo', tipo_usuario='profesor') }}"
                    class="role-btn profesor"
                >
                    <i class="bi bi-person-workspace"></i>
                    Profesor
                </a>

            </div>

        </section>

    </main>

    <div class="footer-text">
        LMS UPQ · Universidad Politécnica de Querétaro · 2026
    </div>

    <a
        href="{{ url_for('auth.login_tipo', tipo_usuario='administrador') }}"
        class="admin-access"
        title="Acceso administrativo"
        aria-label="Acceso administrativo"
    >
        <i class="bi bi-gear-fill"></i>
    </a>

</body>
</html>
````

## File: LMS-main/templates/separador.txt
````

````

## File: LMS-main/01_schema.sql
````sql
-- ============================================================
-- LMS UPQ - Esquema inicial para PostgreSQL
-- Convertido desde models.py (MySQL) a PostgreSQL
-- Ejecutar contra una base de datos vacía:
--   psql -U <usuario> -d lms_upq -f 01_schema.sql
-- ============================================================

BEGIN;

-- ------------------------------------------------------------
-- Extensiones necesarias
-- ------------------------------------------------------------
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ------------------------------------------------------------
-- Tipos ENUM (equivalentes a los ENUM de MySQL en models.py)
-- ------------------------------------------------------------
DO $$ BEGIN
    CREATE TYPE estado_inscripcion AS ENUM ('ACTIVO', 'BAJA', 'FINALIZADO');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE estado_material AS ENUM ('BORRADOR', 'PUBLICADO', 'ARCHIVADO');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE alcance_material AS ENUM ('TODA_LA_CLASE', 'ALUMNOS_SELECCIONADOS');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE tipo_recurso AS ENUM ('PDF', 'IMAGEN', 'VIDEO', 'AUDIO', 'DOCUMENTO', 'PRESENTACION', 'ENLACE');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

-- ------------------------------------------------------------
-- Función utilitaria para actualizar automáticamente
-- la columna actualizado_en (equivalente a ON UPDATE
-- CURRENT_TIMESTAMP de MySQL, que Postgres no soporta nativo)
-- ------------------------------------------------------------
CREATE OR REPLACE FUNCTION set_actualizado_en()
RETURNS TRIGGER AS $$
BEGIN
    NEW.actualizado_en = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- ------------------------------------------------------------
-- Tabla: roles
-- ------------------------------------------------------------
CREATE TABLE roles (
    id              SMALLSERIAL PRIMARY KEY,
    nombre          VARCHAR(30) NOT NULL UNIQUE,
    descripcion     VARCHAR(150),
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW()
);

-- ------------------------------------------------------------
-- Tabla: carreras
-- ------------------------------------------------------------
CREATE TABLE carreras (
    id              SERIAL PRIMARY KEY,
    clave           VARCHAR(20) NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    activa          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_carreras_actualizado_en
    BEFORE UPDATE ON carreras
    FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();

-- ------------------------------------------------------------
-- Tabla: periodos_academicos
-- ------------------------------------------------------------
CREATE TABLE periodos_academicos (
    id              SERIAL PRIMARY KEY,
    nombre          VARCHAR(80) NOT NULL UNIQUE,
    fecha_inicio    DATE NOT NULL,
    fecha_fin       DATE NOT NULL,
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_periodo_fechas CHECK (fecha_fin >= fecha_inicio)
);

CREATE TRIGGER trg_periodos_actualizado_en
    BEFORE UPDATE ON periodos_academicos
    FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();

-- ------------------------------------------------------------
-- Tabla: usuarios
-- ------------------------------------------------------------
CREATE TABLE usuarios (
    id                  BIGSERIAL PRIMARY KEY,
    rol_id              SMALLINT NOT NULL REFERENCES roles(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    nombre              VARCHAR(80) NOT NULL,
    apellido_paterno    VARCHAR(80) NOT NULL,
    apellido_materno    VARCHAR(80),
    correo              VARCHAR(150) NOT NULL UNIQUE,
    password_hash       VARCHAR(255) NOT NULL,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    ultimo_acceso       TIMESTAMP,
    creado_en           TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_usuarios_rol ON usuarios (rol_id);
CREATE INDEX idx_usuarios_activo ON usuarios (activo);
CREATE INDEX idx_usuarios_nombre ON usuarios (apellido_paterno, apellido_materno, nombre);

CREATE TRIGGER trg_usuarios_actualizado_en
    BEFORE UPDATE ON usuarios
    FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();

-- ------------------------------------------------------------
-- Tabla: alumnos
-- ------------------------------------------------------------
CREATE TABLE alumnos (
    id              BIGSERIAL PRIMARY KEY,
    usuario_id      BIGINT NOT NULL UNIQUE REFERENCES usuarios(id) ON DELETE CASCADE ON UPDATE CASCADE,
    carrera_id      INTEGER NOT NULL REFERENCES carreras(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    matricula       VARCHAR(30) NOT NULL UNIQUE,
    cuatrimestre    SMALLINT NOT NULL,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_alumnos_cuatrimestre CHECK (cuatrimestre BETWEEN 1 AND 12)
);

CREATE INDEX idx_alumnos_carrera ON alumnos (carrera_id);

CREATE TRIGGER trg_alumnos_actualizado_en
    BEFORE UPDATE ON alumnos
    FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();

-- ------------------------------------------------------------
-- Tabla: profesores
-- ------------------------------------------------------------
CREATE TABLE profesores (
    id                  BIGSERIAL PRIMARY KEY,
    usuario_id          BIGINT NOT NULL UNIQUE REFERENCES usuarios(id) ON DELETE CASCADE ON UPDATE CASCADE,
    numero_empleado     VARCHAR(30) NOT NULL UNIQUE,
    especialidad        VARCHAR(150),
    creado_en           TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TRIGGER trg_profesores_actualizado_en
    BEFORE UPDATE ON profesores
    FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();

-- ------------------------------------------------------------
-- Tabla: materias
-- ------------------------------------------------------------
CREATE TABLE materias (
    id              BIGSERIAL PRIMARY KEY,
    clave           VARCHAR(30) NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    descripcion     TEXT,
    activa          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_materias_nombre ON materias (nombre);
CREATE INDEX idx_materias_activa ON materias (activa);

CREATE TRIGGER trg_materias_actualizado_en
    BEFORE UPDATE ON materias
    FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();

-- ------------------------------------------------------------
-- Tabla: clases
-- ------------------------------------------------------------
CREATE TABLE clases (
    id              BIGSERIAL PRIMARY KEY,
    materia_id      BIGINT NOT NULL REFERENCES materias(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    periodo_id      INTEGER NOT NULL REFERENCES periodos_academicos(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    codigo_clase    VARCHAR(30) NOT NULL UNIQUE,
    nombre_grupo    VARCHAR(50) NOT NULL,
    descripcion     TEXT,
    activa          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_clase_materia_periodo_grupo UNIQUE (materia_id, periodo_id, nombre_grupo)
);

CREATE INDEX idx_clases_materia ON clases (materia_id);
CREATE INDEX idx_clases_periodo ON clases (periodo_id);
CREATE INDEX idx_clases_activa ON clases (activa);

CREATE TRIGGER trg_clases_actualizado_en
    BEFORE UPDATE ON clases
    FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();

-- ------------------------------------------------------------
-- Tabla: clase_profesores
-- ------------------------------------------------------------
CREATE TABLE clase_profesores (
    clase_id        BIGINT NOT NULL REFERENCES clases(id) ON DELETE CASCADE ON UPDATE CASCADE,
    profesor_id     BIGINT NOT NULL REFERENCES profesores(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    es_titular      BOOLEAN NOT NULL DEFAULT TRUE,
    asignado_en     TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (clase_id, profesor_id)
);

CREATE INDEX idx_clase_profesores_profesor ON clase_profesores (profesor_id);

-- ------------------------------------------------------------
-- Tabla: inscripciones
-- ------------------------------------------------------------
CREATE TABLE inscripciones (
    id              BIGSERIAL PRIMARY KEY,
    clase_id        BIGINT NOT NULL REFERENCES clases(id) ON DELETE CASCADE ON UPDATE CASCADE,
    alumno_id       BIGINT NOT NULL REFERENCES alumnos(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    estado          estado_inscripcion NOT NULL DEFAULT 'ACTIVO',
    inscrito_en     TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_inscripcion_clase_alumno UNIQUE (clase_id, alumno_id)
);

CREATE INDEX idx_inscripciones_alumno ON inscripciones (alumno_id);
CREATE INDEX idx_inscripciones_estado ON inscripciones (estado);

CREATE TRIGGER trg_inscripciones_actualizado_en
    BEFORE UPDATE ON inscripciones
    FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();

-- ------------------------------------------------------------
-- Tabla: materiales
-- ------------------------------------------------------------
CREATE TABLE materiales (
    id                          BIGSERIAL PRIMARY KEY,
    clase_id                    BIGINT NOT NULL REFERENCES clases(id) ON DELETE CASCADE ON UPDATE CASCADE,
    profesor_id                 BIGINT NOT NULL REFERENCES profesores(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    titulo                      VARCHAR(200) NOT NULL,
    descripcion_corta           VARCHAR(500),
    introduccion                TEXT NOT NULL,
    objetivo                    TEXT NOT NULL,
    metodologia_trabajo         TEXT NOT NULL,
    detalles_material            TEXT NOT NULL,
    referencias_bibliograficas  TEXT NOT NULL,
    conclusion                  TEXT NOT NULL,
    portada_ruta                VARCHAR(500),
    estado                      estado_material NOT NULL DEFAULT 'BORRADOR',
    alcance                     alcance_material NOT NULL DEFAULT 'TODA_LA_CLASE',
    permite_descarga            BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_publicacion           TIMESTAMP,
    activo                      BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en                   TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en               TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_materiales_clase ON materiales (clase_id);
CREATE INDEX idx_materiales_profesor ON materiales (profesor_id);
CREATE INDEX idx_materiales_estado ON materiales (estado);
CREATE INDEX idx_materiales_publicacion ON materiales (fecha_publicacion);
CREATE INDEX idx_materiales_activo ON materiales (activo);

CREATE TRIGGER trg_materiales_actualizado_en
    BEFORE UPDATE ON materiales
    FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();

-- ------------------------------------------------------------
-- Tabla: material_alumnos
-- ------------------------------------------------------------
CREATE TABLE material_alumnos (
    material_id     BIGINT NOT NULL REFERENCES materiales(id) ON DELETE CASCADE ON UPDATE CASCADE,
    alumno_id       BIGINT NOT NULL REFERENCES alumnos(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    asignado_en     TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (material_id, alumno_id)
);

CREATE INDEX idx_material_alumnos_alumno ON material_alumnos (alumno_id);

-- ------------------------------------------------------------
-- Tabla: recursos_material
-- ------------------------------------------------------------
CREATE TABLE recursos_material (
    id                  BIGSERIAL PRIMARY KEY,
    material_id         BIGINT NOT NULL REFERENCES materiales(id) ON DELETE CASCADE ON UPDATE CASCADE,
    tipo                tipo_recurso NOT NULL,
    nombre_original     VARCHAR(255) NOT NULL,
    ubicacion           VARCHAR(500) NOT NULL,
    mime_type           VARCHAR(120),
    tamanio_bytes       BIGINT,
    texto_alternativo   VARCHAR(300),
    descripcion         VARCHAR(500),
    orden               INTEGER NOT NULL DEFAULT 1,
    creado_en           TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_recursos_material ON recursos_material (material_id);
CREATE INDEX idx_recursos_tipo ON recursos_material (tipo);
CREATE INDEX idx_recursos_orden ON recursos_material (material_id, orden);

-- ------------------------------------------------------------
-- Tabla: consultas_material
-- ------------------------------------------------------------
CREATE TABLE consultas_material (
    id                  BIGSERIAL PRIMARY KEY,
    material_id         BIGINT NOT NULL REFERENCES materiales(id) ON DELETE CASCADE ON UPDATE CASCADE,
    alumno_id           BIGINT NOT NULL REFERENCES alumnos(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    primera_consulta    TIMESTAMP NOT NULL DEFAULT NOW(),
    ultima_consulta     TIMESTAMP NOT NULL DEFAULT NOW(),
    numero_consultas    INTEGER NOT NULL DEFAULT 1,
    CONSTRAINT uq_consulta_material_alumno UNIQUE (material_id, alumno_id)
);

CREATE INDEX idx_consultas_alumno ON consultas_material (alumno_id);
CREATE INDEX idx_consultas_ultima ON consultas_material (ultima_consulta);

COMMIT;
````

## File: LMS-main/02_seed_roles.sql
````sql
-- ============================================================
-- LMS UPQ - Catálogo base de roles (idempotente)
-- Ejecutar después de 01_schema.sql:
--   psql -U <usuario> -d lms_upq -f 02_seed_roles.sql
-- ============================================================

INSERT INTO roles (nombre, descripcion) VALUES
    ('ADMINISTRADOR', 'Gestiona usuarios, materias, clases y asignaciones'),
    ('PROFESOR',       'Crea y publica materiales educativos'),
    ('ALUMNO',         'Consulta los materiales educativos asignados')
ON CONFLICT (nombre) DO NOTHING;
````

## File: LMS-main/03_init_admin.py
````python
"""
LMS UPQ - Verificación / creación del usuario Administrador inicial
=====================================================================

Este script es IDEMPOTENTE:
  1. Se conecta a la base de datos PostgreSQL.
  2. Verifica si ya existe un usuario con rol ADMINISTRADOR.
  3. Si YA EXISTE  -> no hace nada más (no vuelve a crear ni modificar).
  4. Si NO EXISTE  -> crea el rol ADMINISTRADOR (si hace falta) y crea
     el usuario administrador con la contraseña indicada.

Requiere que 01_schema.sql (y opcionalmente 02_seed_roles.sql) ya se
hayan ejecutado contra la base de datos.

Uso:
    python 03_init_admin.py

Variables de entorno soportadas (todas opcionales, con valores por
defecto pensados para desarrollo local):

    DATABASE_URL            postgresql://usuario:password@host:puerto/bd
    ADMIN_NOMBRE            Nombre del administrador            (default: Admin)
    ADMIN_APELLIDO_PATERNO  Apellido paterno                    (default: UPQ)
    ADMIN_APELLIDO_MATERNO  Apellido materno                    (default: Sistema)
    ADMIN_CORREO            Correo institucional                (default: admin@upq.edu.mx)
    ADMIN_PASSWORD          Contraseña inicial                  (si no se define, se solicita
                                                                  de forma interactiva y oculta)

Dependencias:
    pip install psycopg2-binary python-dotenv werkzeug
"""

import os
import sys
from getpass import getpass

try:
    import psycopg2
    import psycopg2.extras
except ImportError:
    sys.exit(
        "Falta la dependencia psycopg2-binary.\n"
        "Instálala con: pip install psycopg2-binary"
    )

try:
    from werkzeug.security import generate_password_hash
except ImportError:
    sys.exit(
        "Falta la dependencia werkzeug (ya viene con Flask).\n"
        "Instálala con: pip install werkzeug"
    )

try:
    from dotenv import load_dotenv
    # override=True: si ya existe una variable DATABASE_URL "vieja" en la
    # sesión de la terminal (por ejemplo, de una prueba anterior con MySQL),
    # el valor del archivo .env tiene prioridad para evitar confusiones.
    load_dotenv(override=True)
except ImportError:
    # python-dotenv es opcional: si no está instalado simplemente
    # se usan las variables de entorno ya presentes en el sistema.
    pass


DEFAULT_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/lms_upq"

ROL_ADMINISTRADOR = "ADMINISTRADOR"
ROL_DESCRIPCION = "Gestiona usuarios, materias, clases y asignaciones"


def normalizar_dsn(url):
    """
    Acepta tanto 'postgresql://...' (libpq) como 'postgresql+psycopg2://...'
    (formato de SQLAlchemy) y valida que sea una URL de PostgreSQL.
    """
    if url.startswith("postgresql+psycopg2://"):
        return url.replace("postgresql+psycopg2://", "postgresql://", 1)

    if url.startswith("postgres+psycopg2://"):
        return url.replace("postgres+psycopg2://", "postgresql://", 1)

    if not url.startswith("postgresql://") and not url.startswith("postgres://"):
        sys.exit(
            "DATABASE_URL no parece ser una cadena de conexión de "
            f"PostgreSQL válida:\n  {url}\n\n"
            "Debe verse así:\n"
            "  DATABASE_URL=postgresql://usuario:password@host:5432/lms_upq"
        )

    return url


def obtener_conexion():
    """
    En vez de pasarle a psycopg2 el DSN completo como una sola cadena,
    se parsea y se conecta con parámetros individuales. Esto evita un
    bug conocido de psycopg2 en Windows: cuando el DSN de texto trae
    caracteres no-ASCII (tildes, ñ, etc. en usuario/contraseña/host),
    el parser interno de la cadena de conexión lanza
    UnicodeDecodeError al reconstruirla. Pasando los parámetros por
    separado y fijando client_encoding='utf8' se evita el problema.
    """
    from urllib.parse import urlparse, unquote

    raw_url = os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL)
    url = normalizar_dsn(raw_url)

    partes = urlparse(url)

    try:
        return psycopg2.connect(
            host=partes.hostname or "localhost",
            port=partes.port or 5432,
            dbname=(partes.path or "/lms_upq").lstrip("/"),
            user=unquote(partes.username) if partes.username else None,
            password=unquote(partes.password) if partes.password else None,
            client_encoding="utf8",
            # Fuerza a PostgreSQL a devolver los mensajes de error en
            # inglés/ASCII para ESTA conexión. Muchas instalaciones de
            # PostgreSQL en Windows en español configuran lc_messages
            # en español (ej. "la autenticación password falló"), y
            # esos mensajes con tildes/ñ hacen que psycopg2 en Windows
            # lance UnicodeDecodeError en vez de mostrar el error real.
            options="-c lc_messages=C",
        )
    except UnicodeDecodeError:
        sys.exit(
            "PostgreSQL devolvió un mensaje de error en español (con "
            "tildes/ñ) que psycopg2 no pudo decodificar en Windows, por "
            "lo que no se puede ver el error real desde este script.\n\n"
            "Verifica manualmente con psql, que sí muestra el mensaje "
            "correctamente:\n"
            '  psql -U tu_usuario -h localhost -p 5432 -d lms_upq\n\n'
            "Causas más comunes: contraseña incorrecta, la base de datos "
            "'lms_upq' no existe todavía, o el servicio de PostgreSQL no "
            "está corriendo."
        )
    except psycopg2.OperationalError as error:
        sys.exit(f"No fue posible conectar a la base de datos:\n{error}")


def obtener_o_crear_rol_admin(cursor):
    cursor.execute(
        "SELECT id FROM roles WHERE nombre = %s",
        (ROL_ADMINISTRADOR,),
    )
    fila = cursor.fetchone()

    if fila:
        return fila["id"]

    cursor.execute(
        """
        INSERT INTO roles (nombre, descripcion)
        VALUES (%s, %s)
        RETURNING id
        """,
        (ROL_ADMINISTRADOR, ROL_DESCRIPCION),
    )

    return cursor.fetchone()["id"]


def existe_administrador(cursor):
    cursor.execute(
        """
        SELECT u.id, u.correo
        FROM usuarios u
        JOIN roles r ON r.id = u.rol_id
        WHERE r.nombre = %s
        LIMIT 1
        """,
        (ROL_ADMINISTRADOR,),
    )

    return cursor.fetchone()


def solicitar_datos_admin():
    nombre = os.getenv("ADMIN_NOMBRE", "Admin")
    apellido_paterno = os.getenv("ADMIN_APELLIDO_PATERNO", "UPQ")
    apellido_materno = os.getenv("ADMIN_APELLIDO_MATERNO", "Sistema")
    correo = os.getenv("ADMIN_CORREO", "admin@upq.edu.mx").strip().lower()

    password = os.getenv("ADMIN_PASSWORD")

    if not password:
        password = getpass(
            f"Define la contraseña inicial para {correo}: "
        )

        confirmacion = getpass("Confirma la contraseña: ")

        if password != confirmacion:
            sys.exit("Las contraseñas no coinciden. Operación cancelada.")

        if len(password) < 8:
            sys.exit("La contraseña debe tener al menos 8 caracteres.")

    return {
        "nombre": nombre,
        "apellido_paterno": apellido_paterno,
        "apellido_materno": apellido_materno,
        "correo": correo,
        "password": password,
    }


def crear_administrador(cursor, rol_id, datos):
    cursor.execute(
        """
        INSERT INTO usuarios (
            rol_id, nombre, apellido_paterno, apellido_materno,
            correo, password_hash, activo
        )
        VALUES (%s, %s, %s, %s, %s, %s, TRUE)
        RETURNING id, correo
        """,
        (
            rol_id,
            datos["nombre"],
            datos["apellido_paterno"],
            datos["apellido_materno"],
            datos["correo"],
            generate_password_hash(datos["password"]),
        ),
    )

    return cursor.fetchone()


def main():
    conexion = obtener_conexion()
    conexion.autocommit = False

    try:
        cursor = conexion.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        administrador_existente = existe_administrador(cursor)

        if administrador_existente:
            print(
                "Ya existe un usuario administrador en la base de datos "
                f"({administrador_existente['correo']}). "
                "No se realiza ninguna creación."
            )
            conexion.rollback()
            return

        print("No se encontró ningún usuario administrador. Creando uno nuevo...")

        rol_id = obtener_o_crear_rol_admin(cursor)
        datos = solicitar_datos_admin()

        correo_duplicado_query = "SELECT id FROM usuarios WHERE correo = %s"
        cursor.execute(correo_duplicado_query, (datos["correo"],))

        if cursor.fetchone():
            conexion.rollback()
            sys.exit(
                f"Ya existe un usuario (no administrador) con el correo "
                f"{datos['correo']}. Usa otro correo o revisa manualmente."
            )

        nuevo_admin = crear_administrador(cursor, rol_id, datos)

        conexion.commit()

        print(
            "Administrador creado correctamente:\n"
            f"  id:     {nuevo_admin['id']}\n"
            f"  correo: {nuevo_admin['correo']}"
        )

    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


if __name__ == "__main__":
    main()
````

## File: LMS-main/04_seed_carreras.sql
````sql
-- ============================================================
-- LMS UPQ - Oferta académica (idempotente)
-- Ingenierías y Licenciaturas de la Universidad Politécnica de
-- Querétaro. Sistema cuatrimestral.
-- Ejecutar después de 01_schema.sql:
--   psql "$DATABASE_URL" -f 04_seed_carreras.sql
-- ============================================================

INSERT INTO carreras (clave, nombre, activa) VALUES
    -- Ingenierías
    ('IMECA',  'Ingeniería Mecatrónica', TRUE),
    ('ITAUTO', 'Ingeniería en Tecnología Automotriz', TRUE),
    ('ITIID',  'Ingeniería en Tecnologías de la Información e Innovación Digital', TRUE),
    ('ISC',    'Ingeniería en Sistemas Computacionales', TRUE),
    ('ITMA',   'Ingeniería en Tecnologías de Manufactura / Manufactura Avanzada', TRUE),
    ('IRT',    'Ingeniería en Redes y Telecomunicaciones', TRUE),
    ('IAD',    'Inteligencia Artificial y Datos', TRUE),

    -- Licenciaturas
    ('LAGE',   'Administración y Gestión Empresarial / Administración', TRUE),
    ('LCIA',   'Comercio Internacional y Aduanas / Negocios Internacionales', TRUE)

ON CONFLICT (clave) DO NOTHING;
````

## File: LMS-main/06_seed_material_demo.py
````python
"""
LMS UPQ - Material educativo de prueba: Estructura de Datos
================================================================

A diferencia de 05_seed_datos_prueba_isc.py (que crea profesores y
alumnos desde cero), este script asume que YA EXISTEN profesores y
alumnos de prueba en la base de datos (como ya es tu caso) y solo
agrega lo que falta para tener un material educativo real de
ejemplo:

  1. Verifica/crea la materia "Estructura de Datos" (4to cuatrimestre
     de la retícula oficial de ISC que compartiste).
  2. Verifica/crea un periodo académico vigente.
  3. Verifica/crea una Clase para esa materia.
  4. Asigna al primer profesor de prueba encontrado como titular.
  5. Inscribe a los alumnos de prueba encontrados (si no lo estaban).
  6. Crea una Unidad ("Unidad 1: Introducción a las Estructuras de
     Datos").
  7. Crea un Material completo (con las 6 secciones de la metodología
     Uskov redactadas, no placeholders) dentro de esa unidad,
     publicado y con descarga permitida.

Es IDEMPOTENTE: se puede correr varias veces sin duplicar nada.

Uso:
    python 06_seed_material_demo.py
"""

import os
import sys
from urllib.parse import unquote, urlparse

try:
    import psycopg2
    import psycopg2.extras
except ImportError:
    sys.exit("Falta psycopg2-binary. Instálalo con: pip install psycopg2-binary")

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


DEFAULT_DATABASE_URL = "postgresql://postgres:postgres@localhost:5432/lms_upq"

MATERIA_CLAVE = "ISC-27"
MATERIA_NOMBRE = "Estructura de Datos"

PERIODO_NOMBRE = os.getenv("SEED_PERIODO_NOMBRE", "Septiembre-Diciembre 2026")
PERIODO_INICIO = os.getenv("SEED_PERIODO_INICIO", "2026-09-01")
PERIODO_FIN = os.getenv("SEED_PERIODO_FIN", "2026-12-19")

CODIGO_CLASE = "ISC-27-DEMO-A"
NOMBRE_GRUPO = "A"

UNIDAD_TITULO = "Unidad 1: Introducción a las Estructuras de Datos"
UNIDAD_DESCRIPCION = (
    "Fundamentos sobre organización y manipulación eficiente de "
    "datos en memoria: arreglos, listas ligadas, pilas y colas."
)

MATERIAL = {
    "titulo": "Introducción a las Estructuras de Datos Lineales",
    "descripcion_corta": (
        "Panorama general de arreglos, listas ligadas, pilas y colas: "
        "qué problema resuelven, cómo se comparan entre sí y cuándo "
        "conviene usar cada una."
    ),
    "introduccion": (
        "Toda aplicación de software necesita almacenar y organizar "
        "información para poder procesarla de forma eficiente. Una "
        "estructura de datos es precisamente eso: una forma "
        "organizada de guardar un conjunto de datos en memoria, "
        "junto con las operaciones que permiten acceder a ellos, "
        "modificarlos o recorrerlos. La elección de la estructura "
        "correcta afecta directamente el rendimiento de un programa: "
        "la misma tarea puede tomar milisegundos o minutos "
        "dependiendo de si los datos están organizados de la forma "
        "adecuada para el problema que se quiere resolver. En esta "
        "unidad se estudian las estructuras de datos lineales más "
        "utilizadas en la práctica profesional: arreglos, listas "
        "ligadas, pilas y colas."
    ),
    "objetivo": (
        "Al finalizar esta unidad, el alumno será capaz de: "
        "(1) explicar las diferencias de implementación y desempeño "
        "entre arreglos y listas ligadas; "
        "(2) implementar operaciones básicas (inserción, eliminación "
        "y búsqueda) sobre listas ligadas simples; "
        "(3) implementar una pila y una cola usando ambas "
        "representaciones (arreglo y lista ligada); y "
        "(4) seleccionar la estructura de datos más adecuada según "
        "los requisitos de tiempo y espacio de un problema dado."
    ),
    "metodologia_trabajo": (
        "El trabajo de la unidad combina exposición teórica breve "
        "con práctica de codificación inmediata. Cada estructura se "
        "presenta primero de forma conceptual (con diagramas de "
        "memoria), después se analiza su complejidad algorítmica "
        "(notación Big-O) para las operaciones principales, y "
        "finalmente se implementa en el lenguaje de programación "
        "visto en el curso. Se recomienda resolver primero los "
        "ejercicios de trazado en papel (dibujar cómo cambia la "
        "estructura en memoria paso a paso) antes de escribir "
        "código, ya que esto reduce errores de implementación. Al "
        "cierre de la unidad se entrega una práctica integradora que "
        "combina las cuatro estructuras vistas."
    ),
    "detalles_material": (
        "1. Arreglos (arrays): bloque contiguo de memoria de tamaño "
        "fijo. Acceso a cualquier elemento en tiempo constante O(1) "
        "mediante índice, pero insertar o eliminar en medio del "
        "arreglo requiere desplazar elementos, con costo O(n).\n\n"
        "2. Listas ligadas (linked lists): secuencia de nodos donde "
        "cada nodo almacena un dato y una referencia (puntero) al "
        "siguiente nodo. Insertar o eliminar al inicio cuesta O(1), "
        "pero acceder a un elemento por posición requiere recorrer "
        "la lista, con costo O(n). No requieren que la memoria sea "
        "contigua ni de tamaño fijo.\n\n"
        "3. Pilas (stacks): estructura con disciplina LIFO (Last In, "
        "First Out) — el último elemento en entrar es el primero en "
        "salir. Operaciones principales: push (insertar) y pop "
        "(extraer), ambas en O(1). Se usan, por ejemplo, para el "
        "manejo de llamadas a funciones (call stack) y para "
        "deshacer/rehacer acciones.\n\n"
        "4. Colas (queues): estructura con disciplina FIFO (First "
        "In, First Out) — el primer elemento en entrar es el primero "
        "en salir. Operaciones principales: enqueue (insertar al "
        "final) y dequeue (extraer del frente), ambas en O(1) cuando "
        "se implementan correctamente. Se usan en sistemas de "
        "colas de impresión, procesamiento de tareas y algoritmos de "
        "recorrido de grafos como BFS.\n\n"
        "Comparación de complejidad (peor caso):\n"
        "- Acceso por índice: arreglo O(1), lista ligada O(n)\n"
        "- Inserción al inicio: arreglo O(n), lista ligada O(1)\n"
        "- Búsqueda de un valor: ambas O(n)"
    ),
    "referencias_bibliograficas": (
        "Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. "
        "(2022). Introduction to Algorithms (4th ed.). MIT Press.\n\n"
        "Goodrich, M. T., Tamassia, R., & Goldwasser, M. H. (2014). "
        "Data Structures and Algorithms in Python. Wiley.\n\n"
        "Weiss, M. A. (2013). Data Structures and Algorithm Analysis "
        "in C++ (4th ed.). Pearson."
    ),
    "conclusion": (
        "Las estructuras de datos lineales son la base sobre la que "
        "se construyen estructuras más complejas (árboles, tablas "
        "hash, grafos) que se verán en unidades posteriores. No "
        "existe una estructura universalmente mejor: la decisión "
        "correcta siempre depende de qué operación se realiza con "
        "más frecuencia en el problema específico que se está "
        "resolviendo. Dominar el análisis de complejidad permite "
        "justificar esa decisión con criterios técnicos, en vez de "
        "elegir por costumbre."
    ),
}


def normalizar_dsn(url):
    if url.startswith("postgresql+psycopg2://"):
        return url.replace("postgresql+psycopg2://", "postgresql://", 1)
    if url.startswith("postgres+psycopg2://"):
        return url.replace("postgres+psycopg2://", "postgresql://", 1)
    if not url.startswith("postgresql://") and not url.startswith("postgres://"):
        sys.exit(f"DATABASE_URL inválida: {url}")
    return url


def obtener_conexion():
    url = normalizar_dsn(os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL))
    partes = urlparse(url)

    try:
        return psycopg2.connect(
            host=partes.hostname or "localhost",
            port=partes.port or 5432,
            dbname=(partes.path or "/lms_upq").lstrip("/"),
            user=unquote(partes.username) if partes.username else None,
            password=unquote(partes.password) if partes.password else None,
            client_encoding="utf8",
            options="-c lc_messages=C",
        )
    except psycopg2.OperationalError as error:
        sys.exit(f"No fue posible conectar a la base de datos:\n{error}")


def obtener_o_crear_materia(cur):
    cur.execute("SELECT id FROM materias WHERE nombre = %s", (MATERIA_NOMBRE,))
    fila = cur.fetchone()

    if fila:
        return fila["id"]

    cur.execute(
        """
        INSERT INTO materias (clave, nombre, activa)
        VALUES (%s, %s, TRUE)
        ON CONFLICT (clave) DO UPDATE SET nombre = EXCLUDED.nombre
        RETURNING id
        """,
        (MATERIA_CLAVE, MATERIA_NOMBRE),
    )
    materia_id = cur.fetchone()["id"]
    print(f"Materia creada: {MATERIA_NOMBRE}")
    return materia_id


def obtener_o_crear_periodo(cur):
    cur.execute("SELECT id FROM periodos_academicos WHERE nombre = %s", (PERIODO_NOMBRE,))
    fila = cur.fetchone()

    if fila:
        return fila["id"]

    cur.execute("SELECT id FROM periodos_academicos WHERE activo = TRUE LIMIT 1")
    fila = cur.fetchone()

    if fila:
        return fila["id"]

    cur.execute(
        """
        INSERT INTO periodos_academicos (nombre, fecha_inicio, fecha_fin, activo)
        VALUES (%s, %s, %s, TRUE)
        RETURNING id
        """,
        (PERIODO_NOMBRE, PERIODO_INICIO, PERIODO_FIN),
    )
    periodo_id = cur.fetchone()["id"]
    print(f"Periodo académico creado: {PERIODO_NOMBRE}")
    return periodo_id


def obtener_primer_profesor(cur):
    cur.execute(
        """
        SELECT p.id, u.nombre, u.apellido_paterno, u.correo
        FROM profesores p
        JOIN usuarios u ON u.id = p.usuario_id
        WHERE u.activo = TRUE
        ORDER BY p.id
        LIMIT 1
        """
    )
    fila = cur.fetchone()

    if not fila:
        sys.exit(
            "No hay ningún profesor registrado en la base de datos.\n"
            "Crea al menos uno (por ejemplo con 05_seed_datos_prueba_isc.py "
            "o desde el panel de administrador) antes de correr este script."
        )

    return fila


def obtener_alumnos(cur, limite=10):
    cur.execute(
        """
        SELECT a.id
        FROM alumnos a
        JOIN usuarios u ON u.id = a.usuario_id
        WHERE u.activo = TRUE
        ORDER BY a.id
        LIMIT %s
        """,
        (limite,),
    )
    return [fila["id"] for fila in cur.fetchall()]


def obtener_o_crear_clase(cur, materia_id, periodo_id):
    cur.execute("SELECT id FROM clases WHERE codigo_clase = %s", (CODIGO_CLASE,))
    fila = cur.fetchone()

    if fila:
        return fila["id"]

    cur.execute(
        """
        INSERT INTO clases (materia_id, periodo_id, codigo_clase, nombre_grupo, activa)
        VALUES (%s, %s, %s, %s, TRUE)
        RETURNING id
        """,
        (materia_id, periodo_id, CODIGO_CLASE, NOMBRE_GRUPO),
    )
    clase_id = cur.fetchone()["id"]
    print(f"Clase creada: {CODIGO_CLASE}")
    return clase_id


def asignar_profesor_a_clase(cur, clase_id, profesor_id):
    cur.execute(
        "SELECT 1 FROM clase_profesores WHERE clase_id = %s AND profesor_id = %s",
        (clase_id, profesor_id),
    )

    if cur.fetchone():
        return

    cur.execute(
        """
        INSERT INTO clase_profesores (clase_id, profesor_id, es_titular)
        VALUES (%s, %s, TRUE)
        """,
        (clase_id, profesor_id),
    )
    print("Profesor asignado como titular de la clase.")


def inscribir_alumnos(cur, clase_id, alumnos_ids):
    inscritos = 0

    for alumno_id in alumnos_ids:
        cur.execute(
            "SELECT 1 FROM inscripciones WHERE clase_id = %s AND alumno_id = %s",
            (clase_id, alumno_id),
        )

        if cur.fetchone():
            continue

        cur.execute(
            """
            INSERT INTO inscripciones (clase_id, alumno_id, estado)
            VALUES (%s, %s, 'ACTIVO')
            """,
            (clase_id, alumno_id),
        )
        inscritos += 1

    if inscritos:
        print(f"Alumnos inscritos en la clase de prueba: {inscritos}")


def obtener_o_crear_unidad(cur, clase_id):
    cur.execute(
        "SELECT id FROM unidades WHERE clase_id = %s AND titulo = %s",
        (clase_id, UNIDAD_TITULO),
    )
    fila = cur.fetchone()

    if fila:
        return fila["id"]

    cur.execute(
        """
        INSERT INTO unidades (clase_id, titulo, descripcion, orden, activa)
        VALUES (%s, %s, %s, 1, TRUE)
        RETURNING id
        """,
        (clase_id, UNIDAD_TITULO, UNIDAD_DESCRIPCION),
    )
    unidad_id = cur.fetchone()["id"]
    print(f"Unidad creada: {UNIDAD_TITULO}")
    return unidad_id


def crear_material_si_hace_falta(cur, unidad_id, profesor_id):
    cur.execute(
        "SELECT id FROM materiales WHERE unidad_id = %s AND titulo = %s",
        (unidad_id, MATERIAL["titulo"]),
    )

    if cur.fetchone():
        print("El material de prueba ya existía. No se creó de nuevo.")
        return

    cur.execute(
        """
        INSERT INTO materiales (
            unidad_id, profesor_id, titulo, descripcion_corta,
            introduccion, objetivo, metodologia_trabajo,
            detalles_material, referencias_bibliograficas, conclusion,
            estado, alcance, permite_descarga, fecha_publicacion, activo
        )
        VALUES (
            %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s,
            'PUBLICADO', 'TODA_LA_CLASE', TRUE, NOW(), TRUE
        )
        RETURNING id
        """,
        (
            unidad_id,
            profesor_id,
            MATERIAL["titulo"],
            MATERIAL["descripcion_corta"],
            MATERIAL["introduccion"],
            MATERIAL["objetivo"],
            MATERIAL["metodologia_trabajo"],
            MATERIAL["detalles_material"],
            MATERIAL["referencias_bibliograficas"],
            MATERIAL["conclusion"],
        ),
    )
    material_id = cur.fetchone()["id"]
    print(f"Material creado y publicado: {MATERIAL['titulo']} (id={material_id})")


def main():
    conexion = obtener_conexion()
    conexion.autocommit = False

    try:
        cur = conexion.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

        materia_id = obtener_o_crear_materia(cur)
        periodo_id = obtener_o_crear_periodo(cur)
        clase_id = obtener_o_crear_clase(cur, materia_id, periodo_id)

        profesor = obtener_primer_profesor(cur)
        asignar_profesor_a_clase(cur, clase_id, profesor["id"])

        alumnos_ids = obtener_alumnos(cur)
        inscribir_alumnos(cur, clase_id, alumnos_ids)

        unidad_id = obtener_o_crear_unidad(cur, clase_id)
        crear_material_si_hace_falta(cur, unidad_id, profesor["id"])

        conexion.commit()

        print("\nListo. Resumen:")
        print(f"  Materia: {MATERIA_NOMBRE}")
        print(f"  Clase:   {CODIGO_CLASE}")
        print(f"  Unidad:  {UNIDAD_TITULO}")
        print(f"  Profesor dueño: {profesor['nombre']} {profesor['apellido_paterno']} ({profesor['correo']})")
        print(f"  Alumnos con acceso: {len(alumnos_ids)}")
        print("\nInicia sesión con ese profesor para verlo en 'Mis materiales',")
        print("o con cualquiera de esos alumnos para verlo en 'Mis clases'.")

    except Exception:
        conexion.rollback()
        raise
    finally:
        conexion.close()


if __name__ == "__main__":
    main()
````

## File: LMS-main/app.py
````python
import click

from flask import Flask, flash, redirect, render_template, url_for
from werkzeug.security import generate_password_hash

from config import Config
from extensions import csrf, db, login_manager, migrate
from models import Rol, Usuario
from routes import register_blueprints
from db_bootstrap import inicializar_base_datos


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    login_manager.login_message = "Inicia sesión para continuar."

    inicializar_base_datos(app, db)

    register_login_manager()
    register_routes(app)
    register_blueprints(app)
    register_cli(app)
    register_error_handlers(app)

    return app


def register_login_manager():
    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(Usuario, int(user_id))
        except (TypeError, ValueError):
            return None

    @login_manager.unauthorized_handler
    def unauthorized():
        flash("Inicia sesión para continuar.", "warning")
        return redirect(url_for("bienvenida"))


def register_routes(app):
    @app.route("/")
    def bienvenida():
        return render_template("Bienvenida.html")


def register_error_handlers(app):
    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        return render_template("errors/500.html"), 500


def register_cli(app):
    @app.cli.command("sembrar-catalogos")
    def seed_catalogs():
        roles = [
            (
                "ADMINISTRADOR",
                "Gestiona usuarios, materias, clases y asignaciones"
            ),
            (
                "PROFESOR",
                "Crea y publica materiales educativos"
            ),
            (
                "ALUMNO",
                "Consulta los materiales educativos asignados"
            ),
        ]

        for nombre, descripcion in roles:
            rol = Rol.query.filter_by(nombre=nombre).first()

            if rol is None:
                rol = Rol(
                    nombre=nombre,
                    descripcion=descripcion
                )
                db.session.add(rol)
            else:
                rol.descripcion = descripcion

        db.session.commit()

        click.echo("Catálogos sembrados correctamente.")

    @app.cli.command("crear-admin")
    def create_admin():
        nombre = click.prompt("Nombre")
        apellido_paterno = click.prompt("Apellido paterno")
        apellido_materno = click.prompt(
            "Apellido materno",
            default="",
            show_default=False
        )
        correo = click.prompt("Correo").strip().lower()
        password = click.prompt(
            "Contraseña",
            hide_input=True,
            confirmation_prompt=True
        )

        rol = Rol.query.filter_by(nombre="ADMINISTRADOR").first()

        if rol is None:
            rol = Rol(
                nombre="ADMINISTRADOR",
                descripcion="Gestiona usuarios, materias, clases y asignaciones"
            )
            db.session.add(rol)
            db.session.flush()

        if Usuario.query.filter_by(correo=correo).first():
            raise click.ClickException(
                "Ya existe un usuario con ese correo."
            )

        usuario = Usuario(
            rol_id=rol.id,
            nombre=nombre.strip(),
            apellido_paterno=apellido_paterno.strip(),
            apellido_materno=apellido_materno.strip() or None,
            correo=correo,
            password_hash=generate_password_hash(password),
            activo=True,
        )

        db.session.add(usuario)
        db.session.commit()

        click.echo("Administrador creado correctamente.")


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
````

## File: LMS-main/base_datos_lms_upq.sql
````sql
-- MySQL dump 10.13  Distrib 8.0.42, for Win64 (x86_64)
--
-- Host: 127.0.0.1    Database: lms_upq
-- ------------------------------------------------------
-- Server version	8.0.42

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `alumnos`
--

DROP TABLE IF EXISTS `alumnos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `alumnos` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `usuario_id` bigint unsigned NOT NULL,
  `carrera_id` int unsigned NOT NULL,
  `matricula` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `cuatrimestre` tinyint unsigned NOT NULL,
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `usuario_id` (`usuario_id`),
  UNIQUE KEY `matricula` (`matricula`),
  KEY `idx_alumnos_carrera` (`carrera_id`),
  CONSTRAINT `fk_alumnos_carreras` FOREIGN KEY (`carrera_id`) REFERENCES `carreras` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_alumnos_usuarios` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `chk_alumnos_cuatrimestre` CHECK ((`cuatrimestre` between 1 and 12))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `alumnos`
--

LOCK TABLES `alumnos` WRITE;
/*!40000 ALTER TABLE `alumnos` DISABLE KEYS */;
/*!40000 ALTER TABLE `alumnos` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `carreras`
--

DROP TABLE IF EXISTS `carreras`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `carreras` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `clave` varchar(20) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nombre` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `activa` tinyint(1) NOT NULL DEFAULT '1',
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `clave` (`clave`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `carreras`
--

LOCK TABLES `carreras` WRITE;
/*!40000 ALTER TABLE `carreras` DISABLE KEYS */;
/*!40000 ALTER TABLE `carreras` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `clase_profesores`
--

DROP TABLE IF EXISTS `clase_profesores`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `clase_profesores` (
  `clase_id` bigint unsigned NOT NULL,
  `profesor_id` bigint unsigned NOT NULL,
  `es_titular` tinyint(1) NOT NULL DEFAULT '1',
  `asignado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`clase_id`,`profesor_id`),
  KEY `idx_clase_profesores_profesor` (`profesor_id`),
  CONSTRAINT `fk_clase_profesores_clase` FOREIGN KEY (`clase_id`) REFERENCES `clases` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_clase_profesores_profesor` FOREIGN KEY (`profesor_id`) REFERENCES `profesores` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `clase_profesores`
--

LOCK TABLES `clase_profesores` WRITE;
/*!40000 ALTER TABLE `clase_profesores` DISABLE KEYS */;
/*!40000 ALTER TABLE `clase_profesores` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `clases`
--

DROP TABLE IF EXISTS `clases`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `clases` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `materia_id` bigint unsigned NOT NULL,
  `periodo_id` int unsigned NOT NULL,
  `codigo_clase` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nombre_grupo` varchar(50) COLLATE utf8mb4_unicode_ci NOT NULL,
  `descripcion` text COLLATE utf8mb4_unicode_ci,
  `activa` tinyint(1) NOT NULL DEFAULT '1',
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `codigo_clase` (`codigo_clase`),
  UNIQUE KEY `uq_clase_materia_periodo_grupo` (`materia_id`,`periodo_id`,`nombre_grupo`),
  KEY `idx_clases_materia` (`materia_id`),
  KEY `idx_clases_periodo` (`periodo_id`),
  KEY `idx_clases_activa` (`activa`),
  CONSTRAINT `fk_clases_materias` FOREIGN KEY (`materia_id`) REFERENCES `materias` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_clases_periodos` FOREIGN KEY (`periodo_id`) REFERENCES `periodos_academicos` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `clases`
--

LOCK TABLES `clases` WRITE;
/*!40000 ALTER TABLE `clases` DISABLE KEYS */;
/*!40000 ALTER TABLE `clases` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `consultas_material`
--

DROP TABLE IF EXISTS `consultas_material`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `consultas_material` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `material_id` bigint unsigned NOT NULL,
  `alumno_id` bigint unsigned NOT NULL,
  `primera_consulta` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `ultima_consulta` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `numero_consultas` int unsigned NOT NULL DEFAULT '1',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_consulta_material_alumno` (`material_id`,`alumno_id`),
  KEY `idx_consultas_alumno` (`alumno_id`),
  KEY `idx_consultas_ultima` (`ultima_consulta`),
  CONSTRAINT `fk_consultas_alumno` FOREIGN KEY (`alumno_id`) REFERENCES `alumnos` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_consultas_material` FOREIGN KEY (`material_id`) REFERENCES `materiales` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `consultas_material`
--

LOCK TABLES `consultas_material` WRITE;
/*!40000 ALTER TABLE `consultas_material` DISABLE KEYS */;
/*!40000 ALTER TABLE `consultas_material` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `inscripciones`
--

DROP TABLE IF EXISTS `inscripciones`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `inscripciones` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `clase_id` bigint unsigned NOT NULL,
  `alumno_id` bigint unsigned NOT NULL,
  `estado` enum('ACTIVO','BAJA','FINALIZADO') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'ACTIVO',
  `inscrito_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_inscripcion_clase_alumno` (`clase_id`,`alumno_id`),
  KEY `idx_inscripciones_alumno` (`alumno_id`),
  KEY `idx_inscripciones_estado` (`estado`),
  CONSTRAINT `fk_inscripciones_alumno` FOREIGN KEY (`alumno_id`) REFERENCES `alumnos` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_inscripciones_clase` FOREIGN KEY (`clase_id`) REFERENCES `clases` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `inscripciones`
--

LOCK TABLES `inscripciones` WRITE;
/*!40000 ALTER TABLE `inscripciones` DISABLE KEYS */;
/*!40000 ALTER TABLE `inscripciones` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `material_alumnos`
--

DROP TABLE IF EXISTS `material_alumnos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `material_alumnos` (
  `material_id` bigint unsigned NOT NULL,
  `alumno_id` bigint unsigned NOT NULL,
  `asignado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`material_id`,`alumno_id`),
  KEY `idx_material_alumnos_alumno` (`alumno_id`),
  CONSTRAINT `fk_material_alumnos_alumno` FOREIGN KEY (`alumno_id`) REFERENCES `alumnos` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE,
  CONSTRAINT `fk_material_alumnos_material` FOREIGN KEY (`material_id`) REFERENCES `materiales` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `material_alumnos`
--

LOCK TABLES `material_alumnos` WRITE;
/*!40000 ALTER TABLE `material_alumnos` DISABLE KEYS */;
/*!40000 ALTER TABLE `material_alumnos` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `materiales`
--

DROP TABLE IF EXISTS `materiales`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `materiales` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `clase_id` bigint unsigned NOT NULL,
  `profesor_id` bigint unsigned NOT NULL,
  `titulo` varchar(200) COLLATE utf8mb4_unicode_ci NOT NULL,
  `descripcion_corta` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `introduccion` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `objetivo` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `metodologia_trabajo` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `detalles_material` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `referencias_bibliograficas` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `conclusion` longtext COLLATE utf8mb4_unicode_ci NOT NULL,
  `portada_ruta` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `estado` enum('BORRADOR','PUBLICADO','ARCHIVADO') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'BORRADOR',
  `alcance` enum('TODA_LA_CLASE','ALUMNOS_SELECCIONADOS') COLLATE utf8mb4_unicode_ci NOT NULL DEFAULT 'TODA_LA_CLASE',
  `permite_descarga` tinyint(1) NOT NULL DEFAULT '0',
  `fecha_publicacion` datetime DEFAULT NULL,
  `activo` tinyint(1) NOT NULL DEFAULT '1',
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_materiales_clase` (`clase_id`),
  KEY `idx_materiales_profesor` (`profesor_id`),
  KEY `idx_materiales_estado` (`estado`),
  KEY `idx_materiales_publicacion` (`fecha_publicacion`),
  KEY `idx_materiales_activo` (`activo`),
  CONSTRAINT `fk_materiales_clase` FOREIGN KEY (`clase_id`) REFERENCES `clases` (`id`) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT `fk_materiales_profesor` FOREIGN KEY (`profesor_id`) REFERENCES `profesores` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `materiales`
--

LOCK TABLES `materiales` WRITE;
/*!40000 ALTER TABLE `materiales` DISABLE KEYS */;
/*!40000 ALTER TABLE `materiales` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `materias`
--

DROP TABLE IF EXISTS `materias`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `materias` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `clave` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `nombre` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `descripcion` text COLLATE utf8mb4_unicode_ci,
  `activa` tinyint(1) NOT NULL DEFAULT '1',
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `clave` (`clave`),
  KEY `idx_materias_nombre` (`nombre`),
  KEY `idx_materias_activa` (`activa`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `materias`
--

LOCK TABLES `materias` WRITE;
/*!40000 ALTER TABLE `materias` DISABLE KEYS */;
/*!40000 ALTER TABLE `materias` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `periodos_academicos`
--

DROP TABLE IF EXISTS `periodos_academicos`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `periodos_academicos` (
  `id` int unsigned NOT NULL AUTO_INCREMENT,
  `nombre` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `fecha_inicio` date NOT NULL,
  `fecha_fin` date NOT NULL,
  `activo` tinyint(1) NOT NULL DEFAULT '1',
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nombre` (`nombre`),
  CONSTRAINT `chk_periodo_fechas` CHECK ((`fecha_fin` >= `fecha_inicio`))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `periodos_academicos`
--

LOCK TABLES `periodos_academicos` WRITE;
/*!40000 ALTER TABLE `periodos_academicos` DISABLE KEYS */;
/*!40000 ALTER TABLE `periodos_academicos` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `profesores`
--

DROP TABLE IF EXISTS `profesores`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `profesores` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `usuario_id` bigint unsigned NOT NULL,
  `numero_empleado` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `especialidad` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `usuario_id` (`usuario_id`),
  UNIQUE KEY `numero_empleado` (`numero_empleado`),
  CONSTRAINT `fk_profesores_usuarios` FOREIGN KEY (`usuario_id`) REFERENCES `usuarios` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `profesores`
--

LOCK TABLES `profesores` WRITE;
/*!40000 ALTER TABLE `profesores` DISABLE KEYS */;
/*!40000 ALTER TABLE `profesores` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `recursos_material`
--

DROP TABLE IF EXISTS `recursos_material`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `recursos_material` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `material_id` bigint unsigned NOT NULL,
  `tipo` enum('PDF','IMAGEN','VIDEO','AUDIO','DOCUMENTO','PRESENTACION','ENLACE') COLLATE utf8mb4_unicode_ci NOT NULL,
  `nombre_original` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `ubicacion` varchar(500) COLLATE utf8mb4_unicode_ci NOT NULL,
  `mime_type` varchar(120) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `tamanio_bytes` bigint unsigned DEFAULT NULL,
  `texto_alternativo` varchar(300) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `descripcion` varchar(500) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `orden` int unsigned NOT NULL DEFAULT '1',
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  KEY `idx_recursos_material` (`material_id`),
  KEY `idx_recursos_tipo` (`tipo`),
  KEY `idx_recursos_orden` (`material_id`,`orden`),
  CONSTRAINT `fk_recursos_material` FOREIGN KEY (`material_id`) REFERENCES `materiales` (`id`) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `recursos_material`
--

LOCK TABLES `recursos_material` WRITE;
/*!40000 ALTER TABLE `recursos_material` DISABLE KEYS */;
/*!40000 ALTER TABLE `recursos_material` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `roles`
--

DROP TABLE IF EXISTS `roles`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `roles` (
  `id` tinyint unsigned NOT NULL AUTO_INCREMENT,
  `nombre` varchar(30) COLLATE utf8mb4_unicode_ci NOT NULL,
  `descripcion` varchar(150) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `nombre` (`nombre`)
) ENGINE=InnoDB AUTO_INCREMENT=5 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `roles`
--

LOCK TABLES `roles` WRITE;
/*!40000 ALTER TABLE `roles` DISABLE KEYS */;
INSERT INTO `roles` VALUES (1,'ADMINISTRADOR','Gestiona usuarios, materias, clases y asignaciones','2026-07-13 16:06:47'),(2,'PROFESOR','Crea y publica materiales educativos','2026-07-13 16:06:47'),(3,'ALUMNO','Consulta los materiales educativos asignados','2026-07-13 16:06:47');
/*!40000 ALTER TABLE `roles` ENABLE KEYS */;
UNLOCK TABLES;

--
-- Table structure for table `usuarios`
--

DROP TABLE IF EXISTS `usuarios`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `usuarios` (
  `id` bigint unsigned NOT NULL AUTO_INCREMENT,
  `rol_id` tinyint unsigned NOT NULL,
  `nombre` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `apellido_paterno` varchar(80) COLLATE utf8mb4_unicode_ci NOT NULL,
  `apellido_materno` varchar(80) COLLATE utf8mb4_unicode_ci DEFAULT NULL,
  `correo` varchar(150) COLLATE utf8mb4_unicode_ci NOT NULL,
  `password_hash` varchar(255) COLLATE utf8mb4_unicode_ci NOT NULL,
  `activo` tinyint(1) NOT NULL DEFAULT '1',
  `ultimo_acceso` datetime DEFAULT NULL,
  `creado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP,
  `actualizado_en` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  UNIQUE KEY `correo` (`correo`),
  KEY `idx_usuarios_rol` (`rol_id`),
  KEY `idx_usuarios_activo` (`activo`),
  KEY `idx_usuarios_nombre` (`apellido_paterno`,`apellido_materno`,`nombre`),
  CONSTRAINT `fk_usuarios_roles` FOREIGN KEY (`rol_id`) REFERENCES `roles` (`id`) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB AUTO_INCREMENT=2 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Dumping data for table `usuarios`
--

LOCK TABLES `usuarios` WRITE;
/*!40000 ALTER TABLE `usuarios` DISABLE KEYS */;
INSERT INTO `usuarios` VALUES (1,1,'Admin','UPQ','Sistema','admin@upq.edu.mx','pbkdf2:sha256:1000000$lmsupqadmin$d341f1856c12d52c274269311fb064e3bea912b8de3b5db7b4a1e701eb24650c',1,NULL,'2026-07-26 13:33:44','2026-07-26 13:33:44');
/*!40000 ALTER TABLE `usuarios` ENABLE KEYS */;
UNLOCK TABLES;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-07-26 13:43:13
````

## File: LMS-main/config.py
````python
import os
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "clave-secreta-lms-upq-2026"
    )

    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@localhost:5432/lms_upq"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 280,
    }

    MAX_CONTENT_LENGTH = int(
        os.getenv("MAX_CONTENT_LENGTH", "2147483648")
    )

    UPLOAD_FOLDER = os.getenv(
        "UPLOAD_FOLDER",
        str(BASE_DIR / "uploads" / "materiales")
    )

    WTF_CSRF_TIME_LIMIT = None

    ALLOWED_EXTENSIONS = {
        "pdf",
        "png",
        "jpg",
        "jpeg",
        "gif",
        "webp",
        "mp4",
        "webm",
        "mp3",
        "wav",
        "doc",
        "docx",
        "ppt",
        "pptx",
        "xls",
        "xlsx",
        "txt",
    }


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "TEST_DATABASE_URL",
        "sqlite:///:memory:"
    )
````

## File: LMS-main/db_bootstrap.py
````python
"""
LMS UPQ - Bootstrap de base de datos
=====================================

Este módulo se ejecuta automáticamente al arrancar la aplicación
(ver app.py -> create_app()). Es completamente IDEMPOTENTE:

  1. Si el esquema (tablas) todavía NO existe -> lo crea por completo
     (tipos ENUM, tablas, índices, triggers) y siembra los roles base
     y la oferta académica de la UPQ.
     Si el esquema YA existe -> no hace nada de esto (no se vuelve a
     ejecutar).

  2. Siempre revisa si ya existe un usuario ADMINISTRADOR:
       - Si ya existe -> no hace nada más.
       - Si no existe -> lo crea usando los datos definidos en el
         archivo .env (ADMIN_NOMBRE, ADMIN_APELLIDO_PATERNO,
         ADMIN_APELLIDO_MATERNO, ADMIN_CORREO, ADMIN_PASSWORD).

No depende de scripts externos (.sql / .sh): todo vive en este
archivo para poder invocarse directamente desde app.py.
"""

import os

from werkzeug.security import generate_password_hash


# ------------------------------------------------------------
# DDL completo del esquema (equivalente a postgresql/01_schema.sql,
# sin BEGIN/COMMIT porque la transacción se maneja aquí mismo).
# ------------------------------------------------------------
SCHEMA_SQL = """
CREATE EXTENSION IF NOT EXISTS pgcrypto;

DO $$ BEGIN
    CREATE TYPE estado_inscripcion AS ENUM ('ACTIVO', 'BAJA', 'FINALIZADO');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE estado_material AS ENUM ('BORRADOR', 'PUBLICADO', 'ARCHIVADO');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE alcance_material AS ENUM ('TODA_LA_CLASE', 'ALUMNOS_SELECCIONADOS');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE tipo_recurso AS ENUM ('PDF', 'IMAGEN', 'VIDEO', 'AUDIO', 'DOCUMENTO', 'PRESENTACION', 'ENLACE');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE OR REPLACE FUNCTION set_actualizado_en()
RETURNS TRIGGER AS $$
BEGIN
    NEW.actualizado_en = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TABLE IF NOT EXISTS roles (
    id              SMALLSERIAL PRIMARY KEY,
    nombre          VARCHAR(30) NOT NULL UNIQUE,
    descripcion     VARCHAR(150),
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS carreras (
    id              SERIAL PRIMARY KEY,
    clave           VARCHAR(20) NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    activa          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW()
);

DO $$ BEGIN
    CREATE TRIGGER trg_carreras_actualizado_en
        BEFORE UPDATE ON carreras
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS periodos_academicos (
    id              SERIAL PRIMARY KEY,
    nombre          VARCHAR(80) NOT NULL UNIQUE,
    fecha_inicio    DATE NOT NULL,
    fecha_fin       DATE NOT NULL,
    activo          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_periodo_fechas CHECK (fecha_fin >= fecha_inicio)
);

DO $$ BEGIN
    CREATE TRIGGER trg_periodos_actualizado_en
        BEFORE UPDATE ON periodos_academicos
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS usuarios (
    id                  BIGSERIAL PRIMARY KEY,
    rol_id              SMALLINT NOT NULL REFERENCES roles(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    nombre              VARCHAR(80) NOT NULL,
    apellido_paterno    VARCHAR(80) NOT NULL,
    apellido_materno    VARCHAR(80),
    correo              VARCHAR(150) NOT NULL UNIQUE,
    password_hash       VARCHAR(255) NOT NULL,
    activo              BOOLEAN NOT NULL DEFAULT TRUE,
    ultimo_acceso       TIMESTAMP,
    creado_en           TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en      TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_usuarios_rol ON usuarios (rol_id);
CREATE INDEX IF NOT EXISTS idx_usuarios_activo ON usuarios (activo);
CREATE INDEX IF NOT EXISTS idx_usuarios_nombre ON usuarios (apellido_paterno, apellido_materno, nombre);

DO $$ BEGIN
    CREATE TRIGGER trg_usuarios_actualizado_en
        BEFORE UPDATE ON usuarios
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS alumnos (
    id              BIGSERIAL PRIMARY KEY,
    usuario_id      BIGINT NOT NULL UNIQUE REFERENCES usuarios(id) ON DELETE CASCADE ON UPDATE CASCADE,
    carrera_id      INTEGER NOT NULL REFERENCES carreras(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    matricula       VARCHAR(30) NOT NULL UNIQUE,
    cuatrimestre    SMALLINT NOT NULL,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_alumnos_cuatrimestre CHECK (cuatrimestre BETWEEN 1 AND 12)
);

CREATE INDEX IF NOT EXISTS idx_alumnos_carrera ON alumnos (carrera_id);

DO $$ BEGIN
    CREATE TRIGGER trg_alumnos_actualizado_en
        BEFORE UPDATE ON alumnos
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS profesores (
    id                  BIGSERIAL PRIMARY KEY,
    usuario_id          BIGINT NOT NULL UNIQUE REFERENCES usuarios(id) ON DELETE CASCADE ON UPDATE CASCADE,
    numero_empleado     VARCHAR(30) NOT NULL UNIQUE,
    especialidad        VARCHAR(150),
    creado_en           TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en      TIMESTAMP NOT NULL DEFAULT NOW()
);

DO $$ BEGIN
    CREATE TRIGGER trg_profesores_actualizado_en
        BEFORE UPDATE ON profesores
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS materias (
    id              BIGSERIAL PRIMARY KEY,
    clave           VARCHAR(30) NOT NULL UNIQUE,
    nombre          VARCHAR(150) NOT NULL,
    descripcion     TEXT,
    activa          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_materias_nombre ON materias (nombre);
CREATE INDEX IF NOT EXISTS idx_materias_activa ON materias (activa);

DO $$ BEGIN
    CREATE TRIGGER trg_materias_actualizado_en
        BEFORE UPDATE ON materias
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS clases (
    id              BIGSERIAL PRIMARY KEY,
    materia_id      BIGINT NOT NULL REFERENCES materias(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    periodo_id      INTEGER NOT NULL REFERENCES periodos_academicos(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    codigo_clase    VARCHAR(30) NOT NULL UNIQUE,
    nombre_grupo    VARCHAR(50) NOT NULL,
    descripcion     TEXT,
    activa          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_clase_materia_periodo_grupo UNIQUE (materia_id, periodo_id, nombre_grupo)
);

CREATE INDEX IF NOT EXISTS idx_clases_materia ON clases (materia_id);
CREATE INDEX IF NOT EXISTS idx_clases_periodo ON clases (periodo_id);
CREATE INDEX IF NOT EXISTS idx_clases_activa ON clases (activa);

DO $$ BEGIN
    CREATE TRIGGER trg_clases_actualizado_en
        BEFORE UPDATE ON clases
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS clase_profesores (
    clase_id        BIGINT NOT NULL REFERENCES clases(id) ON DELETE CASCADE ON UPDATE CASCADE,
    profesor_id     BIGINT NOT NULL REFERENCES profesores(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    es_titular      BOOLEAN NOT NULL DEFAULT TRUE,
    asignado_en     TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (clase_id, profesor_id)
);

CREATE INDEX IF NOT EXISTS idx_clase_profesores_profesor ON clase_profesores (profesor_id);

CREATE TABLE IF NOT EXISTS unidades (
    id              BIGSERIAL PRIMARY KEY,
    clase_id        BIGINT NOT NULL REFERENCES clases(id) ON DELETE CASCADE ON UPDATE CASCADE,
    titulo          VARCHAR(200) NOT NULL,
    descripcion     TEXT,
    orden           INTEGER NOT NULL DEFAULT 1,
    activa          BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en       TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_unidades_clase ON unidades (clase_id);
CREATE INDEX IF NOT EXISTS idx_unidades_orden ON unidades (clase_id, orden);

DO $$ BEGIN
    CREATE TRIGGER trg_unidades_actualizado_en
        BEFORE UPDATE ON unidades
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS inscripciones (
    id              BIGSERIAL PRIMARY KEY,
    clase_id        BIGINT NOT NULL REFERENCES clases(id) ON DELETE CASCADE ON UPDATE CASCADE,
    alumno_id       BIGINT NOT NULL REFERENCES alumnos(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    estado          estado_inscripcion NOT NULL DEFAULT 'ACTIVO',
    inscrito_en     TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en  TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_inscripcion_clase_alumno UNIQUE (clase_id, alumno_id)
);

CREATE INDEX IF NOT EXISTS idx_inscripciones_alumno ON inscripciones (alumno_id);
CREATE INDEX IF NOT EXISTS idx_inscripciones_estado ON inscripciones (estado);

DO $$ BEGIN
    CREATE TRIGGER trg_inscripciones_actualizado_en
        BEFORE UPDATE ON inscripciones
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS materiales (
    id                          BIGSERIAL PRIMARY KEY,
    unidad_id                   BIGINT NOT NULL REFERENCES unidades(id) ON DELETE CASCADE ON UPDATE CASCADE,
    profesor_id                 BIGINT NOT NULL REFERENCES profesores(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    titulo                      VARCHAR(200) NOT NULL,
    descripcion_corta           VARCHAR(500),
    introduccion                TEXT NOT NULL,
    objetivo                    TEXT NOT NULL,
    metodologia_trabajo         TEXT NOT NULL,
    detalles_material           TEXT NOT NULL,
    referencias_bibliograficas  TEXT NOT NULL,
    conclusion                  TEXT NOT NULL,
    portada_ruta                VARCHAR(500),
    estado                      estado_material NOT NULL DEFAULT 'BORRADOR',
    alcance                     alcance_material NOT NULL DEFAULT 'TODA_LA_CLASE',
    permite_descarga            BOOLEAN NOT NULL DEFAULT FALSE,
    fecha_publicacion           TIMESTAMP,
    activo                      BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en                   TIMESTAMP NOT NULL DEFAULT NOW(),
    actualizado_en              TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_materiales_unidad ON materiales (unidad_id);
CREATE INDEX IF NOT EXISTS idx_materiales_profesor ON materiales (profesor_id);
CREATE INDEX IF NOT EXISTS idx_materiales_estado ON materiales (estado);
CREATE INDEX IF NOT EXISTS idx_materiales_publicacion ON materiales (fecha_publicacion);
CREATE INDEX IF NOT EXISTS idx_materiales_activo ON materiales (activo);

DO $$ BEGIN
    CREATE TRIGGER trg_materiales_actualizado_en
        BEFORE UPDATE ON materiales
        FOR EACH ROW EXECUTE FUNCTION set_actualizado_en();
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS material_alumnos (
    material_id     BIGINT NOT NULL REFERENCES materiales(id) ON DELETE CASCADE ON UPDATE CASCADE,
    alumno_id       BIGINT NOT NULL REFERENCES alumnos(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    asignado_en     TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (material_id, alumno_id)
);

CREATE INDEX IF NOT EXISTS idx_material_alumnos_alumno ON material_alumnos (alumno_id);

CREATE TABLE IF NOT EXISTS material_colaboradores (
    material_id     BIGINT NOT NULL REFERENCES materiales(id) ON DELETE CASCADE ON UPDATE CASCADE,
    profesor_id     BIGINT NOT NULL REFERENCES profesores(id) ON DELETE CASCADE ON UPDATE CASCADE,
    autorizado_en   TIMESTAMP NOT NULL DEFAULT NOW(),
    PRIMARY KEY (material_id, profesor_id)
);

CREATE INDEX IF NOT EXISTS idx_material_colaboradores_profesor ON material_colaboradores (profesor_id);

CREATE TABLE IF NOT EXISTS recursos_material (
    id                  BIGSERIAL PRIMARY KEY,
    material_id         BIGINT NOT NULL REFERENCES materiales(id) ON DELETE CASCADE ON UPDATE CASCADE,
    tipo                tipo_recurso NOT NULL,
    nombre_original     VARCHAR(255) NOT NULL,
    ubicacion           VARCHAR(500) NOT NULL,
    mime_type           VARCHAR(120),
    tamanio_bytes       BIGINT,
    texto_alternativo   VARCHAR(300),
    descripcion         VARCHAR(500),
    orden               INTEGER NOT NULL DEFAULT 1,
    creado_en           TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_recursos_material ON recursos_material (material_id);
CREATE INDEX IF NOT EXISTS idx_recursos_tipo ON recursos_material (tipo);
CREATE INDEX IF NOT EXISTS idx_recursos_orden ON recursos_material (material_id, orden);

CREATE TABLE IF NOT EXISTS consultas_material (
    id                  BIGSERIAL PRIMARY KEY,
    material_id         BIGINT NOT NULL REFERENCES materiales(id) ON DELETE CASCADE ON UPDATE CASCADE,
    alumno_id           BIGINT NOT NULL REFERENCES alumnos(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    primera_consulta    TIMESTAMP NOT NULL DEFAULT NOW(),
    ultima_consulta     TIMESTAMP NOT NULL DEFAULT NOW(),
    numero_consultas    INTEGER NOT NULL DEFAULT 1,
    CONSTRAINT uq_consulta_material_alumno UNIQUE (material_id, alumno_id)
);

CREATE INDEX IF NOT EXISTS idx_consultas_alumno ON consultas_material (alumno_id);
CREATE INDEX IF NOT EXISTS idx_consultas_ultima ON consultas_material (ultima_consulta);
"""


# ------------------------------------------------------------
# Semillas: roles base y oferta académica de la UPQ.
# Con ON CONFLICT DO NOTHING son seguras de ejecutar siempre,
# pero solo se llaman la primera vez (cuando el esquema aún
# no existía) para no hacer trabajo de más en cada arranque.
# ------------------------------------------------------------
ROLES_SQL = """
INSERT INTO roles (nombre, descripcion) VALUES
    ('ADMINISTRADOR', 'Gestiona usuarios, materias, clases y asignaciones'),
    ('PROFESOR',       'Crea y publica materiales educativos'),
    ('ALUMNO',         'Consulta los materiales educativos asignados')
ON CONFLICT (nombre) DO NOTHING;
"""

CARRERAS_SQL = """
INSERT INTO carreras (clave, nombre, activa) VALUES
    ('IMECA',  'Ingeniería Mecatrónica', TRUE),
    ('ITAUTO', 'Ingeniería en Tecnología Automotriz', TRUE),
    ('ITIID',  'Ingeniería en Tecnologías de la Información e Innovación Digital', TRUE),
    ('ISC',    'Ingeniería en Sistemas Computacionales', TRUE),
    ('ITMA',   'Ingeniería en Tecnologías de Manufactura / Manufactura Avanzada', TRUE),
    ('IRT',    'Ingeniería en Redes y Telecomunicaciones', TRUE),
    ('IAD',    'Inteligencia Artificial y Datos', TRUE),
    ('LAGE',   'Administración y Gestión Empresarial / Administración', TRUE),
    ('LCIA',   'Comercio Internacional y Aduanas / Negocios Internacionales', TRUE)
ON CONFLICT (clave) DO NOTHING;
"""


def _esquema_existe(cursor):
    cursor.execute(
        """
        SELECT EXISTS (
            SELECT 1 FROM information_schema.tables
            WHERE table_schema = 'public' AND table_name = 'usuarios'
        )
        """
    )
    return cursor.fetchone()[0]


def _obtener_administrador_existente(cursor):
    cursor.execute(
        """
        SELECT u.correo
        FROM usuarios u
        JOIN roles r ON r.id = u.rol_id
        WHERE r.nombre = 'ADMINISTRADOR'
        LIMIT 1
        """
    )
    return cursor.fetchone()


def _obtener_o_crear_rol_administrador(cursor):
    cursor.execute("SELECT id FROM roles WHERE nombre = 'ADMINISTRADOR'")
    fila = cursor.fetchone()

    if fila:
        return fila[0]

    cursor.execute(
        """
        INSERT INTO roles (nombre, descripcion)
        VALUES ('ADMINISTRADOR', 'Gestiona usuarios, materias, clases y asignaciones')
        RETURNING id
        """
    )
    return cursor.fetchone()[0]


def _crear_administrador_desde_env(cursor):
    """
    Lee los datos del administrador inicial desde las variables de
    entorno (ya cargadas por config.py a partir de .env) y lo crea.
    Si falta ADMIN_PASSWORD, no crea nada y solo avisa por consola
    (no se puede generar una contraseña seria por defecto).
    """
    correo = os.getenv("ADMIN_CORREO", "admin@upq.edu.mx").strip().lower()
    password = os.getenv("ADMIN_PASSWORD")

    if not password:
        print(
            "[bootstrap] No existe un administrador y no se definió "
            "ADMIN_PASSWORD en .env. No se creará ningún usuario. "
            "Agrega ADMIN_CORREO y ADMIN_PASSWORD a tu .env y reinicia "
            "la aplicación."
        )
        return

    nombre = os.getenv("ADMIN_NOMBRE", "Admin")
    apellido_paterno = os.getenv("ADMIN_APELLIDO_PATERNO", "UPQ")
    apellido_materno = os.getenv("ADMIN_APELLIDO_MATERNO", "Sistema")

    rol_id = _obtener_o_crear_rol_administrador(cursor)

    cursor.execute(
        """
        INSERT INTO usuarios (
            rol_id, nombre, apellido_paterno, apellido_materno,
            correo, password_hash, activo
        )
        VALUES (%s, %s, %s, %s, %s, %s, TRUE)
        RETURNING correo
        """,
        (
            rol_id,
            nombre,
            apellido_paterno,
            apellido_materno,
            correo,
            generate_password_hash(password),
        ),
    )

    creado = cursor.fetchone()
    print(f"[bootstrap] Administrador creado correctamente: {creado[0]}")


def inicializar_base_datos(app, db):
    """
    Punto de entrada único. Llamar una vez desde create_app(),
    después de db.init_app(app).
    """
    with app.app_context():
        conexion = db.engine.raw_connection()

        try:
            cursor = conexion.cursor()

            if _esquema_existe(cursor):
                print("[bootstrap] El esquema ya existe. No se vuelve a crear.")
            else:
                print("[bootstrap] Esquema no encontrado. Creando base de datos desde cero...")
                cursor.execute(SCHEMA_SQL)
                cursor.execute(ROLES_SQL)
                cursor.execute(CARRERAS_SQL)
                conexion.commit()
                print("[bootstrap] Esquema, roles y oferta académica creados correctamente.")

            administrador = _obtener_administrador_existente(cursor)

            if administrador:
                print(
                    "[bootstrap] Ya existe un usuario administrador "
                    f"({administrador[0]}). No se realiza ninguna creación."
                )
            else:
                print("[bootstrap] No se encontró ningún administrador. Verificando datos en .env...")
                _crear_administrador_desde_env(cursor)
                conexion.commit()

        except Exception:
            conexion.rollback()
            raise
        finally:
            conexion.close()
````

## File: LMS-main/desktop.ini
````ini
[LocalizedFileNames]
.env.example=@.env.example,0
````

## File: LMS-main/docker-compose.yml
````yaml
services:
  db:
    image: postgres:15-alpine
    container_name: lms_upq_postgres
    restart: always
    environment:
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: 2983
      POSTGRES_DB: lms_upq
    ports:
      - "5432:5432"
    volumes:
      - lms_postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: [ "CMD-SHELL", "pg_isready -U postgres -d lms_upq" ]
      interval: 10s
      timeout: 5s
      retries: 10

  web:
    build: .
    container_name: lms_upq_flask
    restart: always
    depends_on:
      db:
        condition: service_healthy
    environment:
      SECRET_KEY: clave-secreta-lms-upq-2026
      DATABASE_URL: postgresql+psycopg2://postgres:2983@db:5432/lms_upq
      MAX_CONTENT_LENGTH: 2147483648
      UPLOAD_FOLDER: uploads/materiales
      FLASK_ENV: development
    ports:
      - "5000:5001"
    volumes:
      - .:/app
      - lms_uploads:/app/uploads/materiales

volumes:
  lms_postgres_data:
  lms_uploads:
````

## File: LMS-main/Dockerfile
````dockerfile
FROM python:3.13-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .

RUN python -m pip install --upgrade pip
RUN python -m pip install -r requirements.txt

COPY . .

RUN mkdir -p uploads/materiales

EXPOSE 5001

CMD ["flask", "--app", "app", "run", "--host=0.0.0.0", "--port=5001", "--debug"]
````

## File: LMS-main/extensions.py
````python
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect


db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()
````

## File: LMS-main/models.py
````python
from datetime import datetime

from flask_login import UserMixin
from sqlalchemy.dialects.postgresql import ENUM as PGEnum

from extensions import db


# ------------------------------------------------------------
# Tipos ENUM nativos de PostgreSQL.
# create_type=False porque los tipos ya fueron creados por
# postgresql/01_schema.sql (evita que Flask-Migrate/SQLAlchemy
# intente crearlos de nuevo y choque con los existentes).
# ------------------------------------------------------------
EstadoInscripcion = PGEnum(
    "ACTIVO", "BAJA", "FINALIZADO",
    name="estado_inscripcion",
    create_type=False,
)

EstadoMaterial = PGEnum(
    "BORRADOR", "PUBLICADO", "ARCHIVADO",
    name="estado_material",
    create_type=False,
)

AlcanceMaterial = PGEnum(
    "TODA_LA_CLASE", "ALUMNOS_SELECCIONADOS",
    name="alcance_material",
    create_type=False,
)

TipoRecurso = PGEnum(
    "PDF", "IMAGEN", "VIDEO", "AUDIO", "DOCUMENTO", "PRESENTACION", "ENLACE",
    name="tipo_recurso",
    create_type=False,
)


class Rol(db.Model):
    __tablename__ = "roles"

    id = db.Column(
        db.SmallInteger,
        primary_key=True,
        autoincrement=True
    )

    nombre = db.Column(
        db.String(30),
        nullable=False,
        unique=True
    )

    descripcion = db.Column(
        db.String(150),
        nullable=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    usuarios = db.relationship(
        "Usuario",
        back_populates="rol",
        lazy=True
    )

    def __repr__(self):
        return f"<Rol {self.nombre}>"


class Carrera(db.Model):
    __tablename__ = "carreras"

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    clave = db.Column(
        db.String(20),
        nullable=False,
        unique=True
    )

    nombre = db.Column(
        db.String(150),
        nullable=False
    )

    activa = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    alumnos = db.relationship(
        "Alumno",
        back_populates="carrera",
        lazy=True
    )

    def __repr__(self):
        return f"<Carrera {self.nombre}>"


class PeriodoAcademico(db.Model):
    __tablename__ = "periodos_academicos"

    id = db.Column(
        db.Integer,
        primary_key=True,
        autoincrement=True
    )

    nombre = db.Column(
        db.String(80),
        nullable=False,
        unique=True
    )

    fecha_inicio = db.Column(
        db.Date,
        nullable=False
    )

    fecha_fin = db.Column(
        db.Date,
        nullable=False
    )

    activo = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    clases = db.relationship(
        "Clase",
        back_populates="periodo",
        lazy=True
    )

    def __repr__(self):
        return f"<PeriodoAcademico {self.nombre}>"


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    rol_id = db.Column(
        db.SmallInteger,
        db.ForeignKey("roles.id"),
        nullable=False
    )

    nombre = db.Column(
        db.String(80),
        nullable=False
    )

    apellido_paterno = db.Column(
        db.String(80),
        nullable=False
    )

    apellido_materno = db.Column(
        db.String(80),
        nullable=True
    )

    correo = db.Column(
        db.String(150),
        nullable=False,
        unique=True
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    activo = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    ultimo_acceso = db.Column(
        db.DateTime,
        nullable=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    rol = db.relationship(
        "Rol",
        back_populates="usuarios"
    )

    alumno = db.relationship(
        "Alumno",
        back_populates="usuario",
        uselist=False,
        cascade="all, delete-orphan"
    )

    profesor = db.relationship(
        "Profesor",
        back_populates="usuario",
        uselist=False,
        cascade="all, delete-orphan"
    )

    @property
    def nombre_completo(self):
        partes = [
            self.nombre,
            self.apellido_paterno,
            self.apellido_materno
        ]

        return " ".join(
            parte for parte in partes if parte
        )

    @property
    def is_active(self):
        return self.activo

    def __repr__(self):
        return f"<Usuario {self.correo}>"


class Alumno(db.Model):
    __tablename__ = "alumnos"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    usuario_id = db.Column(
        db.BigInteger,
        db.ForeignKey("usuarios.id"),
        nullable=False,
        unique=True
    )

    carrera_id = db.Column(
        db.Integer,
        db.ForeignKey("carreras.id"),
        nullable=False
    )

    matricula = db.Column(
        db.String(30),
        nullable=False,
        unique=True
    )

    cuatrimestre = db.Column(
        db.SmallInteger,
        nullable=False
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    usuario = db.relationship(
        "Usuario",
        back_populates="alumno"
    )

    carrera = db.relationship(
        "Carrera",
        back_populates="alumnos"
    )

    inscripciones = db.relationship(
        "Inscripcion",
        back_populates="alumno",
        lazy=True
    )

    materiales_asignados = db.relationship(
        "MaterialAlumno",
        back_populates="alumno",
        lazy=True
    )

    consultas_material = db.relationship(
        "ConsultaMaterial",
        back_populates="alumno",
        lazy=True
    )

    def __repr__(self):
        return f"<Alumno {self.matricula}>"


class Profesor(db.Model):
    __tablename__ = "profesores"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    usuario_id = db.Column(
        db.BigInteger,
        db.ForeignKey("usuarios.id"),
        nullable=False,
        unique=True
    )

    numero_empleado = db.Column(
        db.String(30),
        nullable=False,
        unique=True
    )

    especialidad = db.Column(
        db.String(150),
        nullable=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    usuario = db.relationship(
        "Usuario",
        back_populates="profesor"
    )

    clases_asignadas = db.relationship(
        "ClaseProfesor",
        back_populates="profesor",
        lazy=True
    )

    materiales = db.relationship(
        "Material",
        back_populates="profesor",
        lazy=True
    )

    materiales_autorizados = db.relationship(
        "MaterialColaborador",
        back_populates="profesor",
        cascade="all, delete-orphan",
        lazy=True
    )

    def __repr__(self):
        return f"<Profesor {self.numero_empleado}>"


class Materia(db.Model):
    __tablename__ = "materias"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    clave = db.Column(
        db.String(30),
        nullable=False,
        unique=True
    )

    nombre = db.Column(
        db.String(150),
        nullable=False
    )

    descripcion = db.Column(
        db.Text,
        nullable=True
    )

    activa = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    clases = db.relationship(
        "Clase",
        back_populates="materia",
        lazy=True
    )

    def __repr__(self):
        return f"<Materia {self.nombre}>"


class Clase(db.Model):
    __tablename__ = "clases"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    materia_id = db.Column(
        db.BigInteger,
        db.ForeignKey("materias.id"),
        nullable=False
    )

    periodo_id = db.Column(
        db.Integer,
        db.ForeignKey("periodos_academicos.id"),
        nullable=False
    )

    codigo_clase = db.Column(
        db.String(30),
        nullable=False,
        unique=True
    )

    nombre_grupo = db.Column(
        db.String(50),
        nullable=False
    )

    descripcion = db.Column(
        db.Text,
        nullable=True
    )

    activa = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    materia = db.relationship(
        "Materia",
        back_populates="clases"
    )

    periodo = db.relationship(
        "PeriodoAcademico",
        back_populates="clases"
    )

    profesores = db.relationship(
        "ClaseProfesor",
        back_populates="clase",
        cascade="all, delete-orphan",
        lazy=True
    )

    inscripciones = db.relationship(
        "Inscripcion",
        back_populates="clase",
        cascade="all, delete-orphan",
        lazy=True
    )

    unidades = db.relationship(
        "Unidad",
        back_populates="clase",
        cascade="all, delete-orphan",
        lazy=True,
        order_by="Unidad.orden"
    )

    def __repr__(self):
        return f"<Clase {self.codigo_clase}>"


class Unidad(db.Model):
    __tablename__ = "unidades"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    clase_id = db.Column(
        db.BigInteger,
        db.ForeignKey("clases.id"),
        nullable=False
    )

    titulo = db.Column(
        db.String(200),
        nullable=False
    )

    descripcion = db.Column(
        db.Text,
        nullable=True
    )

    orden = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )

    activa = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    clase = db.relationship(
        "Clase",
        back_populates="unidades"
    )

    materiales = db.relationship(
        "Material",
        back_populates="unidad",
        cascade="all, delete-orphan",
        lazy=True,
        order_by="Material.creado_en"
    )

    def __repr__(self):
        return f"<Unidad {self.titulo}>"


class ClaseProfesor(db.Model):
    __tablename__ = "clase_profesores"

    clase_id = db.Column(
        db.BigInteger,
        db.ForeignKey("clases.id"),
        primary_key=True
    )

    profesor_id = db.Column(
        db.BigInteger,
        db.ForeignKey("profesores.id"),
        primary_key=True
    )

    es_titular = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    asignado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    clase = db.relationship(
        "Clase",
        back_populates="profesores"
    )

    profesor = db.relationship(
        "Profesor",
        back_populates="clases_asignadas"
    )

    def __repr__(self):
        return f"<ClaseProfesor clase={self.clase_id} profesor={self.profesor_id}>"


class Inscripcion(db.Model):
    __tablename__ = "inscripciones"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    clase_id = db.Column(
        db.BigInteger,
        db.ForeignKey("clases.id"),
        nullable=False
    )

    alumno_id = db.Column(
        db.BigInteger,
        db.ForeignKey("alumnos.id"),
        nullable=False
    )

    estado = db.Column(
        EstadoInscripcion,
        nullable=False,
        default="ACTIVO"
    )

    inscrito_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    clase = db.relationship(
        "Clase",
        back_populates="inscripciones"
    )

    alumno = db.relationship(
        "Alumno",
        back_populates="inscripciones"
    )

    def __repr__(self):
        return f"<Inscripcion clase={self.clase_id} alumno={self.alumno_id}>"


class Material(db.Model):
    __tablename__ = "materiales"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    unidad_id = db.Column(
        db.BigInteger,
        db.ForeignKey("unidades.id"),
        nullable=False
    )

    profesor_id = db.Column(
        db.BigInteger,
        db.ForeignKey("profesores.id"),
        nullable=False
    )

    titulo = db.Column(
        db.String(200),
        nullable=False
    )

    descripcion_corta = db.Column(
        db.String(500),
        nullable=True
    )

    introduccion = db.Column(
        db.Text,
        nullable=False
    )

    objetivo = db.Column(
        db.Text,
        nullable=False
    )

    metodologia_trabajo = db.Column(
        db.Text,
        nullable=False
    )

    detalles_material = db.Column(
        db.Text,
        nullable=False
    )

    referencias_bibliograficas = db.Column(
        db.Text,
        nullable=False
    )

    conclusion = db.Column(
        db.Text,
        nullable=False
    )

    portada_ruta = db.Column(
        db.String(500),
        nullable=True
    )

    estado = db.Column(
        EstadoMaterial,
        nullable=False,
        default="BORRADOR"
    )

    alcance = db.Column(
        AlcanceMaterial,
        nullable=False,
        default="TODA_LA_CLASE"
    )

    permite_descarga = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    fecha_publicacion = db.Column(
        db.DateTime,
        nullable=True
    )

    activo = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    actualizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    unidad = db.relationship(
        "Unidad",
        back_populates="materiales"
    )

    profesor = db.relationship(
        "Profesor",
        back_populates="materiales"
    )

    colaboradores = db.relationship(
        "MaterialColaborador",
        back_populates="material",
        cascade="all, delete-orphan",
        lazy=True
    )

    @property
    def clase(self):
        """Atajo de conveniencia: la clase a la que pertenece este
        material, a través de su unidad."""
        return self.unidad.clase if self.unidad else None

    def es_accesible_por_profesor(self, profesor_id):
        """
        Un profesor puede acceder a este material si:
          - es el dueño (lo creó), o
          - el dueño lo autorizó explícitamente (colaborador).
        """
        if self.profesor_id == profesor_id:
            return True

        return any(
            colaborador.profesor_id == profesor_id
            for colaborador in self.colaboradores
        )

    alumnos_asignados = db.relationship(
        "MaterialAlumno",
        back_populates="material",
        cascade="all, delete-orphan",
        lazy=True
    )

    recursos = db.relationship(
        "RecursoMaterial",
        back_populates="material",
        cascade="all, delete-orphan",
        lazy=True,
        order_by="RecursoMaterial.orden"
    )

    consultas = db.relationship(
        "ConsultaMaterial",
        back_populates="material",
        cascade="all, delete-orphan",
        lazy=True
    )

    def __repr__(self):
        return f"<Material {self.titulo}>"


class MaterialAlumno(db.Model):
    __tablename__ = "material_alumnos"

    material_id = db.Column(
        db.BigInteger,
        db.ForeignKey("materiales.id"),
        primary_key=True
    )

    alumno_id = db.Column(
        db.BigInteger,
        db.ForeignKey("alumnos.id"),
        primary_key=True
    )

    asignado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    material = db.relationship(
        "Material",
        back_populates="alumnos_asignados"
    )

    alumno = db.relationship(
        "Alumno",
        back_populates="materiales_asignados"
    )

    def __repr__(self):
        return f"<MaterialAlumno material={self.material_id} alumno={self.alumno_id}>"


class MaterialColaborador(db.Model):
    """
    Autorización explícita del profesor dueño de un material para que
    OTRO profesor pueda ver y usar ese material (independientemente de
    la clase en la que lo haya creado originalmente).
    """
    __tablename__ = "material_colaboradores"

    material_id = db.Column(
        db.BigInteger,
        db.ForeignKey("materiales.id"),
        primary_key=True
    )

    profesor_id = db.Column(
        db.BigInteger,
        db.ForeignKey("profesores.id"),
        primary_key=True
    )

    autorizado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    material = db.relationship(
        "Material",
        back_populates="colaboradores"
    )

    profesor = db.relationship(
        "Profesor",
        back_populates="materiales_autorizados"
    )

    def __repr__(self):
        return f"<MaterialColaborador material={self.material_id} profesor={self.profesor_id}>"


class RecursoMaterial(db.Model):
    __tablename__ = "recursos_material"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    material_id = db.Column(
        db.BigInteger,
        db.ForeignKey("materiales.id"),
        nullable=False
    )

    tipo = db.Column(
        TipoRecurso,
        nullable=False
    )

    nombre_original = db.Column(
        db.String(255),
        nullable=False
    )

    ubicacion = db.Column(
        db.String(500),
        nullable=False
    )

    mime_type = db.Column(
        db.String(120),
        nullable=True
    )

    tamanio_bytes = db.Column(
        db.BigInteger,
        nullable=True
    )

    texto_alternativo = db.Column(
        db.String(300),
        nullable=True
    )

    descripcion = db.Column(
        db.String(500),
        nullable=True
    )

    orden = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )

    creado_en = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    material = db.relationship(
        "Material",
        back_populates="recursos"
    )

    def __repr__(self):
        return f"<RecursoMaterial {self.nombre_original}>"


class ConsultaMaterial(db.Model):
    __tablename__ = "consultas_material"

    id = db.Column(
        db.BigInteger,
        primary_key=True,
        autoincrement=True
    )

    material_id = db.Column(
        db.BigInteger,
        db.ForeignKey("materiales.id"),
        nullable=False
    )

    alumno_id = db.Column(
        db.BigInteger,
        db.ForeignKey("alumnos.id"),
        nullable=False
    )

    primera_consulta = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    ultima_consulta = db.Column(
        db.DateTime,
        nullable=False,
        default=datetime.utcnow
    )

    numero_consultas = db.Column(
        db.Integer,
        nullable=False,
        default=1
    )

    material = db.relationship(
        "Material",
        back_populates="consultas"
    )

    alumno = db.relationship(
        "Alumno",
        back_populates="consultas_material"
    )

    def __repr__(self):
        return f"<ConsultaMaterial material={self.material_id} alumno={self.alumno_id}>"
````

## File: LMS-main/README.md
````markdown
# LMS UPQ — Inicialización de base de datos en PostgreSQL

Estos scripts crean **desde cero** la base de datos del LMS en PostgreSQL
(convertida desde `models.py`, que actualmente usa tipos de MySQL) y
verifican que exista el usuario **Administrador**, creándolo solo si
no existe.

## Archivos

| Archivo              | Propósito                                                              |
|-----------------------|-------------------------------------------------------------------------|
| `01_schema.sql`      | Crea tipos ENUM, tablas, índices, llaves foráneas y triggers.           |
| `02_seed_roles.sql`  | Inserta los 3 roles base (ADMINISTRADOR, PROFESOR, ALUMNO) si no existen.|
| `04_seed_carreras.sql` | Inserta la oferta académica real de la UPQ (ingenierías y licenciaturas), si no existen. |
| `03_init_admin.py`   | **Idempotente**: si ya hay un administrador, no hace nada; si no, lo crea.|
| `run_init.sh`        | Ejecuta los pasos anteriores en orden.                                  |

## 1. Crear la base de datos vacía

```bash
createdb -U postgres lms_upq
# o bien:
psql -U postgres -c "CREATE DATABASE lms_upq;"
```

## 2. Ejecutar la inicialización

### Opción A — todo junto

```bash
cd postgresql
DATABASE_URL="postgresql://postgres:postgres@localhost:5432/lms_upq" ./run_init.sh
```

### Opción B — paso a paso

```bash
psql "$DATABASE_URL" -f 01_schema.sql
psql "$DATABASE_URL" -f 02_seed_roles.sql
python3 03_init_admin.py
```

Al ejecutar `03_init_admin.py`:

- **Si ya existe un usuario con rol ADMINISTRADOR** → el script imprime
  un mensaje indicando que ya existe y **no ejecuta ninguna inserción**.
- **Si no existe** → pide (o toma de variables de entorno) nombre,
  apellidos, correo y contraseña, y crea el rol ADMINISTRADOR (si
  hiciera falta) y el usuario.

Puedes automatizar la creación sin prompts definiendo variables de
entorno antes de ejecutar el script:

```bash
export ADMIN_NOMBRE="Admin"
export ADMIN_APELLIDO_PATERNO="UPQ"
export ADMIN_APELLIDO_MATERNO="Sistema"
export ADMIN_CORREO="admin@upq.edu.mx"
export ADMIN_PASSWORD="una-contraseña-segura"
python3 03_init_admin.py
```

## 3. Dependencias de Python

```bash
pip install psycopg2-binary python-dotenv werkzeug
```

(`werkzeug` ya viene incluido si tienes Flask instalado, como en
`requirements.txt` del proyecto.)

## 4. Conectar la aplicación Flask a PostgreSQL

Actualmente `config.py` y `.env` apuntan a MySQL
(`mysql+pymysql://...`). Para usar la nueva base en PostgreSQL:

1. Agrega el driver a `requirements.txt`:

   ```
   psycopg2-binary
   ```

2. Cambia `DATABASE_URL` en `.env`:

   ```
   DATABASE_URL=postgresql+psycopg2://usuario:password@localhost:5432/lms_upq
   ```

3. En `models.py`, reemplaza los tipos específicos de MySQL
   (`sqlalchemy.dialects.mysql.BIGINT/TINYINT/ENUM/LONGTEXT`) por los
   tipos genéricos de SQLAlchemy (`db.BigInteger`, `db.SmallInteger`,
   `db.Enum(...)`, `db.Text`), ya que este esquema PostgreSQL usa tipos
   `ENUM` nativos de Postgres (`estado_inscripcion`, `estado_material`,
   `alcance_material`, `tipo_recurso`) en vez de los `ENUM` de MySQL.

> **Nota:** este cambio de motor (MySQL → PostgreSQL) también resuelve
> la inconsistencia detectada entre el Marco Teórico del reporte
> (que documenta PostgreSQL) y el código actual (que usa MySQL).
````

## File: LMS-main/requirements.txt
````
alembic==1.18.5
blinker==1.9.0
cffi==2.1.0
click==8.4.2
colorama==0.4.6
cryptography==50.0.0
Flask==3.1.3
Flask-Login==0.6.3
Flask-Migrate==4.1.0
Flask-SQLAlchemy==3.1.1
Flask-WTF==1.3.0
greenlet==3.5.4
itsdangerous==2.2.0
Jinja2==3.1.6
Mako==1.3.12
MarkupSafe==3.0.3
psycopg2-binary==2.9.12
pycparser==3.0
python-dotenv==1.2.2
SQLAlchemy==2.0.51
typing_extensions==4.16.0
Werkzeug==3.1.8
WTForms==3.2.2
````

## File: LMS-main/run_init.sh
````bash
#!/usr/bin/env bash
# ============================================================
# LMS UPQ - Inicialización completa de la base de datos PostgreSQL
# ============================================================
# Uso:
#   DATABASE_URL="postgresql://usuario:password@host:5432/lms_upq" ./run_init.sh
#
# Requiere: psql (cliente de PostgreSQL) y python3 con
# psycopg2-binary y werkzeug instalados.

set -euo pipefail

DATABASE_URL="${DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/lms_upq}"

echo "==> Usando DATABASE_URL: ${DATABASE_URL}"

echo "==> 1/4 Creando esquema (tablas, tipos, índices, triggers)..."
psql "${DATABASE_URL}" -v ON_ERROR_STOP=1 -f 01_schema.sql

echo "==> 2/4 Sembrando catálogo de roles..."
psql "${DATABASE_URL}" -v ON_ERROR_STOP=1 -f 02_seed_roles.sql

echo "==> 3/4 Sembrando oferta académica (carreras UPQ)..."
psql "${DATABASE_URL}" -v ON_ERROR_STOP=1 -f 04_seed_carreras.sql

echo "==> 4/4 Verificando / creando usuario administrador..."
DATABASE_URL="${DATABASE_URL}" python3 03_init_admin.py

echo "==> Inicialización completada."
````
