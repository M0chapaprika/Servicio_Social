import csv
import io
from datetime import date

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.security import generate_password_hash

from extensions import db
from models import (
    Alumno,
    Carrera,
    Clase,
    ClaseProfesor,
    ConsultaMaterial,
    Inscripcion,
    Materia,
    Material,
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
    stats = {
        "alumnos": Alumno.query.join(Usuario).filter(Usuario.activo.is_(True)).count(),
        "profesores": Profesor.query.join(Usuario).filter(Usuario.activo.is_(True)).count(),
        "materias": Materia.query.filter(Materia.activa.is_(True)).count(),
        "clases": Clase.query.filter(Clase.activa.is_(True)).count(),

        "materiales_publicados": Material.query.filter(Material.estado == "PUBLICADO").count(),
        "materiales_borradores": Material.query.filter(Material.estado == "BORRADOR").count(),
        "consultas_total": ConsultaMaterial.query.count(),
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


@admin_bp.route("/usuarios/<tipo>/plantilla-csv")
@role_required("ADMINISTRADOR")
def descargar_plantilla_csv(tipo):
    if tipo not in {"alumnos", "profesores"}:
        return render_template("errors/404.html"), 404

    output = io.StringIO()
    writer = csv.writer(output)

    if tipo == "alumnos":
        writer.writerow([
            "nombre",
            "apellido_paterno",
            "apellido_materno",
            "correo",
            "identificador",
            "carrera_clave",
            "cuatrimestre",
            "password",
        ])
        writer.writerow([
            "Juan",
            "Pérez",
            "López",
            "juan.perez@upq.edu.mx",
            "123045678",
            "ISC",
            "3",
            "",
        ])
    else:
        writer.writerow([
            "nombre",
            "apellido_paterno",
            "apellido_materno",
            "correo",
            "identificador",
            "especialidad",
            "password",
        ])
        writer.writerow([
            "María",
            "González",
            "Ruiz",
            "maria.gonzalez@upq.edu.mx",
            "EMP-1001",
            "Ingeniería de Software",
            "",
        ])

    csv_content = "\ufeff" + output.getvalue()
    return Response(
        csv_content,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename=plantilla_{tipo}.csv"
        },
    )


@admin_bp.route("/usuarios/<tipo>/importar-csv", methods=["POST"])
@role_required("ADMINISTRADOR")
def importar_usuarios_csv(tipo):
    if tipo not in {"alumnos", "profesores"}:
        return render_template("errors/404.html"), 404

    archivo = request.files.get("archivo_csv")
    if not archivo or not archivo.filename or not archivo.filename.lower().endswith(".csv"):
        flash("Selecciona un archivo CSV válido (.csv).", "danger")
        return redirect(url_for("admin.usuarios", tipo=tipo))

    try:
        contenido = archivo.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        flash("El archivo CSV debe estar codificado en UTF-8.", "danger")
        return redirect(url_for("admin.usuarios", tipo=tipo))

    reader = csv.DictReader(io.StringIO(contenido))
    if not reader.fieldnames:
        flash("El archivo CSV está vacío o no tiene encabezados.", "danger")
        return redirect(url_for("admin.usuarios", tipo=tipo))

    headers_norm = {h.strip().lower() for h in reader.fieldnames if h}
    requeridos = (
        {"nombre", "apellido_paterno", "correo", "identificador", "carrera_clave", "cuatrimestre"}
        if tipo == "alumnos"
        else {"nombre", "apellido_paterno", "correo", "identificador"}
    )
    faltantes = sorted(requeridos - headers_norm)
    if faltantes:
        flash(
            f"Faltan columnas obligatorias en el CSV: {', '.join(faltantes)}.",
            "danger",
        )
        return redirect(url_for("admin.usuarios", tipo=tipo))

    rol = get_role("ALUMNO" if tipo == "alumnos" else "PROFESOR")
    carreras_por_clave = (
        {
            c.clave.strip().upper(): c
            for c in Carrera.query.filter(Carrera.activa.is_(True)).all()
        }
        if tipo == "alumnos"
        else {}
    )

    correos_existentes = {
        row[0].lower()
        for row in db.session.query(Usuario.correo).all()
        if row[0]
    }
    if tipo == "alumnos":
        ids_existentes = {
            row[0]
            for row in db.session.query(Alumno.matricula).all()
            if row[0]
        }
    else:
        ids_existentes = {
            row[0]
            for row in db.session.query(Profesor.numero_empleado).all()
            if row[0]
        }

    creados = 0
    omitidas = []

    for num_fila, raw_row in enumerate(reader, start=2):
        row = {
            (k.strip().lower() if k else ""): (v.strip() if isinstance(v, str) else "")
            for k, v in raw_row.items()
        }

        if not any(row.values()):
            continue

        nombre = row.get("nombre", "")
        apellido_paterno = row.get("apellido_paterno", "")
        apellido_materno = row.get("apellido_materno", "") or None
        correo = row.get("correo", "").lower()
        identificador = row.get("identificador", "")
        password = row.get("password", "") or identificador

        if not nombre or not apellido_paterno or not correo or not identificador:
            omitidas.append(f"Fila {num_fila}: faltan campos obligatorios")
            continue

        if "@" not in correo:
            omitidas.append(f"Fila {num_fila}: correo inválido ({correo})")
            continue

        if correo in correos_existentes:
            omitidas.append(f"Fila {num_fila}: correo duplicado ({correo})")
            continue

        if identificador in ids_existentes:
            etiqueta = "matrícula" if tipo == "alumnos" else "número de empleado"
            omitidas.append(f"Fila {num_fila}: {etiqueta} duplicado ({identificador})")
            continue

        carrera = None
        cuatrimestre = None
        especialidad = None

        if tipo == "alumnos":
            carrera_clave = row.get("carrera_clave", "").upper()
            carrera = carreras_por_clave.get(carrera_clave)
            if carrera is None:
                omitidas.append(f"Fila {num_fila}: clave de carrera inexistente ({carrera_clave or 'vacía'})")
                continue

            cuatri_raw = row.get("cuatrimestre", "")
            try:
                cuatrimestre = int(cuatri_raw)
                if not (1 <= cuatrimestre <= 12):
                    raise ValueError
            except ValueError:
                omitidas.append(f"Fila {num_fila}: cuatrimestre inválido ({cuatri_raw or 'vacío'})")
                continue
        else:
            especialidad = row.get("especialidad", "") or None

        try:
            with db.session.begin_nested():
                usuario = Usuario(
                    nombre=nombre[:80],
                    apellido_paterno=apellido_paterno[:80],
                    apellido_materno=apellido_materno[:80] if apellido_materno else None,
                    correo=correo[:150],
                    password_hash=generate_password_hash(password),
                    activo=True,
                    rol=rol,
                )
                db.session.add(usuario)
                db.session.flush()

                if tipo == "alumnos":
                    perfil = Alumno(
                        usuario_id=usuario.id,
                        matricula=identificador[:30],
                        carrera_id=carrera.id,
                        cuatrimestre=cuatrimestre,
                    )
                else:
                    perfil = Profesor(
                        usuario_id=usuario.id,
                        numero_empleado=identificador[:30],
                        especialidad=especialidad[:150] if especialidad else None,
                    )

                db.session.add(perfil)
                db.session.flush()

            correos_existentes.add(correo)
            ids_existentes.add(identificador)
            creados += 1
        except SQLAlchemyError:
            omitidas.append(f"Fila {num_fila}: error al guardar en base de datos")

    db.session.commit()

    if creados > 0:
        flash(f"Importación completada: se crearon {creados} usuarios.", "success")
    else:
        flash("No se creó ningún usuario nuevo desde el archivo CSV.", "warning")

    if omitidas:
        detalle = " | ".join(omitidas[:8])
        extra = f" ... y {len(omitidas) - 8} filas más." if len(omitidas) > 8 else ""
        flash(f"Filas omitidas ({len(omitidas)}): {detalle}{extra}", "warning")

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