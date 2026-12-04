from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP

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

from extensions import db
from models import (
    Alumno,
    Clase,
    ConsultaMaterial,
    Inscripcion,
    IntentoEvaluacion,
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

    intentos_evaluacion = []
    mejor_calificacion = None
    ultimo_intento = None

    if material_obj.evaluacion:
        intentos_evaluacion = (
            IntentoEvaluacion.query
            .filter_by(
                evaluacion_id=material_obj.evaluacion.id,
                alumno_id=alumno.id
            )
            .order_by(IntentoEvaluacion.numero_intento.desc())
            .all()
        )
        if intentos_evaluacion:
            ultimo_intento = intentos_evaluacion[0]
            mejor_calificacion = max(
                intento.calificacion for intento in intentos_evaluacion
            )

    return render_template(
        "alumno/material.html",
        alumno=alumno,
        material=material_obj,
        intentos_evaluacion=intentos_evaluacion,
        mejor_calificacion=mejor_calificacion,
        ultimo_intento=ultimo_intento
    )


@alumno_bp.route("/materiales/<int:material_id>/evaluacion/enviar", methods=["POST"])
@role_required("ALUMNO")
def enviar_evaluacion(material_id):
    alumno = current_alumno()
    material_obj = Material.query.get_or_404(material_id)

    if not alumno_can_access(material_obj, alumno):
        abort(403)

    evaluacion = material_obj.evaluacion
    if not evaluacion or not evaluacion.activa or not evaluacion.preguntas:
        flash("Este material no tiene una evaluación activa disponible.", "warning")
        return redirect(url_for("alumno.material", material_id=material_obj.id))

    intentos_previos = IntentoEvaluacion.query.filter_by(
        evaluacion_id=evaluacion.id,
        alumno_id=alumno.id
    ).count()

    if intentos_previos >= evaluacion.intentos_maximos:
        flash("Has alcanzado el número máximo de intentos permitidos para esta evaluación.", "danger")
        return redirect(url_for("alumno.material", material_id=material_obj.id) + "#evaluacion")

    total_preguntas = len(evaluacion.preguntas)
    correctas = 0
    respuestas_json = {}

    for pregunta in evaluacion.preguntas:
        raw_opcion = request.form.get(f"pregunta_{pregunta.id}", "").strip()
        opciones_por_id = {opcion.id: opcion for opcion in pregunta.opciones}
        opcion_correcta = next((op for op in pregunta.opciones if op.es_correcta), None)

        seleccionada = (
            opciones_por_id.get(int(raw_opcion))
            if raw_opcion.isdigit()
            else None
        )

        es_correcta = bool(seleccionada and seleccionada.es_correcta)
        if es_correcta:
            correctas += 1

        respuestas_json[str(pregunta.id)] = {
            "opcion_id": seleccionada.id if seleccionada else None,
            "opcion_texto": seleccionada.texto if seleccionada else None,
            "es_correcta": es_correcta,
            "correcta_id": opcion_correcta.id if opcion_correcta else None,
            "correcta_texto": opcion_correcta.texto if opcion_correcta else None,
        }

    calificacion = (
        (Decimal(correctas) * Decimal(100) / Decimal(total_preguntas))
        .quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if total_preguntas > 0
        else Decimal("0.00")
    )

    intento = IntentoEvaluacion(
        evaluacion_id=evaluacion.id,
        alumno_id=alumno.id,
        numero_intento=intentos_previos + 1,
        calificacion=calificacion,
        respuestas_json=respuestas_json,
    )
    db.session.add(intento)
    db.session.commit()

    flash(
        f"Evaluación enviada correctamente. Tu calificación fue {calificacion:.2f} / 100.",
        "success"
    )
    return redirect(url_for("alumno.material", material_id=material_obj.id) + "#evaluacion")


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