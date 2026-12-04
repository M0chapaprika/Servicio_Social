from datetime import datetime
import json
from pathlib import Path
import shutil
import uuid

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    send_from_directory,
    url_for,
)
from flask_login import current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import (
    Alumno,
    BloqueMaterial,
    Clase,
    ClaseProfesor,
    ConsultaMaterial,
    Evaluacion,
    Inscripcion,
    IntentoEvaluacion,
    Material,
    MaterialAlumno,
    MaterialColaborador,
    OpcionPregunta,
    PreguntaEvaluacion,
    Profesor,
    RecursoMaterial,
    Unidad,
    Usuario,
)
from routes.decorators import role_required
from utils.html_sanitizer import sanitizar_html, texto_plano
from utils.material_package import (
    PackageValidationError,
    exportar_material_zip_en_memoria,
    guardar_archivo_extraido_seguro,
    leer_y_validar_paquete_zip,
)


profesor_bp = Blueprint("profesor", __name__, url_prefix="/profesor")


USKOV_FIELDS = [
    "introduccion",
    "objetivo",
    "metodologia_trabajo",
    "detalles_material",
    "referencias_bibliograficas",
    "conclusion",
]

VALID_BLOCK_TYPES = {
    "TEXTO",
    "IMAGEN",
    "VIDEO",
    "AUDIO",
    "DOCUMENTO",
    "ENLACE",
    "DOS_COLUMNAS",
}

VALID_QUESTION_TYPES = {
    "OPCION_MULTIPLE",
    "VERDADERO_FALSO",
}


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
    "xls",
    "xlsx",
    "txt",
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
    return request.form.get(nombre) in {"on", "true", "1", "si", "sí"}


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
        autorizaciones=autorizaciones,
        mis_unidades=unidades_del_profesor(profesor.id)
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


def serializar_bloques_material(material):
    if not material or not material.id:
        return []

    return [
        {
            "id": bloque.id,
            "tipo": bloque.tipo,
            "orden": bloque.orden,
            "titulo": bloque.titulo or "",
            "contenido_html": bloque.contenido_html or "",
            "recurso_id": bloque.recurso_id,
            "url_externa": bloque.url_externa or "",
            "config_json": bloque.config_json or {},
        }
        for bloque in material.bloques
    ]


def serializar_recursos_material(material):
    if not material or not material.id:
        return []

    return [
        {
            "id": recurso.id,
            "tipo": recurso.tipo,
            "nombre_original": recurso.nombre_original,
            "ubicacion": recurso.ubicacion,
        }
        for recurso in material.recursos
    ]


def guardar_material(material, unidad, alumnos, nuevo):
    bloques_iniciales = serializar_bloques_material(material)
    recursos_existentes = serializar_recursos_material(material)

    if request.method == "POST":
        errores = []

        titulo = request.form.get("titulo", "").strip()

        if not titulo:
            errores.append("El titulo del material es obligatorio.")

        for campo in USKOV_FIELDS:
            if not texto_plano(request.form.get(campo, "")):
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

        bloques_raw = request.form.get("bloques_payload", "").strip()
        bloques_data = []
        if bloques_raw:
            try:
                parsed_blocks = json.loads(bloques_raw)
                if isinstance(parsed_blocks, list):
                    bloques_data = parsed_blocks
                else:
                    errores.append("La estructura de bloques de contenido no es valida.")
            except ValueError:
                errores.append("No se pudo interpretar la estructura de bloques de contenido.")

        for bloque in bloques_data:
            if not isinstance(bloque, dict):
                errores.append("Hay un bloque con formato invalido.")
                break

            tipo_bloque = str(bloque.get("tipo", "")).strip().upper()
            if tipo_bloque not in VALID_BLOCK_TYPES:
                errores.append("Hay un bloque con un tipo no permitido.")
                break

            url_bloque = str(bloque.get("url_externa") or "").strip()
            if url_bloque:
                if not (url_bloque.startswith("http://") or url_bloque.startswith("https://")):
                    errores.append("Las URLs de bloques deben comenzar con http:// o https://.")
                    break
                if len(url_bloque) > 500:
                    errores.append("La URL de un bloque no puede superar los 500 caracteres.")
                    break

            file_field = str(bloque.get("file_field") or "").strip()
            if file_field and file_field in request.files:
                archivo_bloque = request.files.get(file_field)
                if archivo_bloque and archivo_bloque.filename:
                    archivos_a_validar.append(archivo_bloque)

        for archivo in archivos_a_validar:
            if not allowed_file(archivo.filename):
                errores.append("Hay archivos con extension no permitida.")
                break

        enlaces_url = request.form.getlist("enlaces_url")
        enlaces_titulo = request.form.getlist("enlaces_titulo")
        enlaces_validos = []

        for idx, raw_url in enumerate(enlaces_url):
            url = raw_url.strip()
            if not url:
                continue

            if not (url.startswith("http://") or url.startswith("https://")):
                errores.append("Los enlaces externos deben comenzar con http:// o https://.")
                break

            if len(url) > 500:
                errores.append("La URL del enlace no puede superar los 500 caracteres.")
                break

            titulo_enlace = (
                enlaces_titulo[idx].strip()
                if idx < len(enlaces_titulo)
                else ""
            )
            enlaces_validos.append((url, (titulo_enlace or url)[:255]))

        if errores:
            for error in errores:
                flash(error, "danger")

            return render_template(
                "profesor/creacion.html" if nuevo else "profesor/editar_material.html",
                material=material,
                unidad=unidad,
                alumnos=alumnos,
                bloques_iniciales=bloques_data or bloques_iniciales,
                recursos_existentes=recursos_existentes
            )

        material.unidad_id = unidad.id
        material.titulo = titulo
        material.descripcion_corta = request.form.get("descripcion_corta", "").strip() or None

        material.introduccion = sanitizar_html(request.form["introduccion"])
        material.objetivo = sanitizar_html(request.form["objetivo"])
        material.metodologia_trabajo = sanitizar_html(request.form["metodologia_trabajo"])
        material.detalles_material = sanitizar_html(request.form["detalles_material"])
        material.referencias_bibliograficas = sanitizar_html(request.form["referencias_bibliograficas"])
        material.conclusion = sanitizar_html(request.form["conclusion"])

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
            uploaded_files=uploaded_files,
            enlaces=enlaces_validos
        )

        if "bloques_payload" in request.form:
            guardar_bloques(
                material=material,
                bloques_data=bloques_data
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
        alumnos=alumnos,
        bloques_iniciales=bloques_iniciales,
        recursos_existentes=recursos_existentes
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


def save_uploads(material, portada, uploaded_files, enlaces=None):
    upload_folder = current_app.config.get("UPLOAD_FOLDER", "uploads/materiales")

    target = Path(upload_folder) / str(material.id)
    target.mkdir(parents=True, exist_ok=True)

    if portada and portada.filename and allowed_file(portada.filename):
        nombre_seguro = f"{uuid.uuid4().hex[:8]}_{secure_filename(portada.filename)}"
        destino = target / nombre_seguro

        portada.save(destino)

        material.portada_ruta = f"{material.id}/{nombre_seguro}"

    start = len(material.recursos)
    descripcion_recurso = request.form.get("descripcion_recurso", "").strip() or None
    texto_alternativo = request.form.get("texto_alternativo", "").strip() or None

    for index, archivo in enumerate(uploaded_files, start=start + 1):
        nombre_seguro = f"{uuid.uuid4().hex[:8]}_{secure_filename(archivo.filename)}"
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
                descripcion=descripcion_recurso,
                texto_alternativo=texto_alternativo,
                orden=index
            )
        )

    next_orden = start + len(uploaded_files) + 1
    for offset, (url, titulo_enlace) in enumerate(enlaces or []):
        db.session.add(
            RecursoMaterial(
                material_id=material.id,
                tipo="ENLACE",
                nombre_original=titulo_enlace,
                ubicacion=url,
                mime_type=None,
                tamanio_bytes=None,
                descripcion=descripcion_recurso,
                texto_alternativo=None,
                orden=next_orden + offset
            )
        )


def guardar_bloques(material, bloques_data):
    for bloque_actual in list(material.bloques):
        db.session.delete(bloque_actual)
    db.session.flush()

    if not bloques_data:
        return

    upload_folder = current_app.config.get("UPLOAD_FOLDER", "uploads/materiales")
    target = Path(upload_folder) / str(material.id)

    recursos_validos = {
        recurso.id
        for recurso in RecursoMaterial.query.filter_by(material_id=material.id).all()
    }
    siguiente_orden_recurso = len(recursos_validos) + 1

    for orden_bloque, item in enumerate(bloques_data, start=1):
        tipo = str(item.get("tipo", "")).strip().upper()
        if tipo not in VALID_BLOCK_TYPES:
            continue

        titulo = str(item.get("titulo") or "").strip()[:200] or None
        raw_html = str(item.get("contenido_html") or "")
        contenido_html = sanitizar_html(raw_html) if texto_plano(raw_html) else None
        url_externa = str(item.get("url_externa") or "").strip()[:500] or None

        recurso_id = None
        raw_recurso_id = item.get("recurso_id")
        if raw_recurso_id is not None and str(raw_recurso_id).isdigit():
            candidato = int(raw_recurso_id)
            if candidato in recursos_validos:
                recurso_id = candidato

        file_field = str(item.get("file_field") or "").strip()
        if file_field and file_field in request.files:
            archivo = request.files.get(file_field)
            if archivo and archivo.filename and allowed_file(archivo.filename):
                target.mkdir(parents=True, exist_ok=True)
                nombre_seguro = f"{uuid.uuid4().hex[:8]}_{secure_filename(archivo.filename)}"
                destino = target / nombre_seguro

                archivo.seek(0, 2)
                tamanio = archivo.tell()
                archivo.seek(0)

                archivo.save(destino)

                nuevo_recurso = RecursoMaterial(
                    material_id=material.id,
                    tipo=resource_type(nombre_seguro, archivo.mimetype),
                    nombre_original=archivo.filename,
                    ubicacion=f"{material.id}/{nombre_seguro}",
                    mime_type=archivo.mimetype,
                    tamanio_bytes=tamanio,
                    descripcion=titulo,
                    texto_alternativo=titulo,
                    orden=siguiente_orden_recurso
                )
                db.session.add(nuevo_recurso)
                db.session.flush()

                recurso_id = nuevo_recurso.id
                recursos_validos.add(recurso_id)
                siguiente_orden_recurso += 1

        config_json = item.get("config_json")
        if not isinstance(config_json, dict) or not config_json:
            config_json = None

        db.session.add(
            BloqueMaterial(
                material_id=material.id,
                tipo=tipo,
                orden=orden_bloque,
                titulo=titulo,
                contenido_html=contenido_html,
                recurso_id=recurso_id,
                url_externa=url_externa,
                config_json=config_json
            )
        )


@profesor_bp.route(
    "/materiales/<int:material_id>/recursos/<int:recurso_id>/eliminar",
    methods=["POST"]
)
@role_required("PROFESOR")
def eliminar_recurso(material_id, recurso_id):
    _, material = profesor_material_propio_or_404(material_id)

    recurso = RecursoMaterial.query.filter_by(
        id=recurso_id,
        material_id=material.id
    ).first_or_404()

    if recurso.tipo != "ENLACE" and recurso.ubicacion:
        upload_folder = Path(current_app.config.get("UPLOAD_FOLDER", "uploads/materiales"))
        archivo_path = upload_folder / recurso.ubicacion
        if archivo_path.is_file():
            archivo_path.unlink(missing_ok=True)

    db.session.delete(recurso)
    db.session.commit()

    flash("Recurso eliminado correctamente.", "success")
    return redirect(
        url_for(
            "profesor.editar_material",
            material_id=material.id
        )
    )


@profesor_bp.route("/materiales/<int:material_id>")
@role_required("PROFESOR")
def detalle_material(material_id):
    profesor, material = profesor_material_visible_or_404(material_id)

    es_dueno = material.profesor_id == profesor.id
    seguimiento_alumnos = []
    resumen_seguimiento = None

    if es_dueno:
        alumnos_clase = alumnos_activos_de_clase(material.unidad.clase_id)
        if material.alcance == "ALUMNOS_SELECCIONADOS":
            asignados_ids = {ma.alumno_id for ma in material.alumnos_asignados}
            alumnos_objetivo = [a for a in alumnos_clase if a.id in asignados_ids]
        else:
            alumnos_objetivo = alumnos_clase

        consultas_por_alumno = {
            c.alumno_id: c
            for c in ConsultaMaterial.query.filter_by(material_id=material.id).all()
        }

        intentos_por_alumno = {}
        tiene_evaluacion = bool(material.evaluacion and material.evaluacion.preguntas)
        if tiene_evaluacion:
            intentos = IntentoEvaluacion.query.filter_by(
                evaluacion_id=material.evaluacion.id
            ).all()
            for intento in intentos:
                entry = intentos_por_alumno.setdefault(
                    intento.alumno_id,
                    {"count": 0, "mejor": None},
                )
                entry["count"] += 1
                if entry["mejor"] is None or intento.calificacion > entry["mejor"]:
                    entry["mejor"] = intento.calificacion

        mejores_notas = []
        consultaron = 0
        for alumno in alumnos_objetivo:
            consulta = consultas_por_alumno.get(alumno.id)
            ev_info = intentos_por_alumno.get(alumno.id, {"count": 0, "mejor": None})
            consultado = consulta is not None
            if consultado:
                consultaron += 1
            if ev_info["mejor"] is not None:
                mejores_notas.append(float(ev_info["mejor"]))

            seguimiento_alumnos.append({
                "alumno": alumno,
                "consultado": consultado,
                "numero_consultas": consulta.numero_consultas if consulta else 0,
                "ultima_consulta": consulta.ultima_consulta if consulta else None,
                "intentos": ev_info["count"],
                "mejor_calificacion": ev_info["mejor"],
            })

        promedio_eval = (
            round(sum(mejores_notas) / len(mejores_notas), 2)
            if mejores_notas
            else None
        )
        resumen_seguimiento = {
            "total_alumnos": len(alumnos_objetivo),
            "consultaron": consultaron,
            "tiene_evaluacion": tiene_evaluacion,
            "evaluados": len(mejores_notas),
            "promedio_evaluacion": promedio_eval,
        }

    return render_template(
        "profesor/detalle_material.html",
        material=material,
        es_dueno=es_dueno,
        mis_unidades=unidades_del_profesor(profesor.id),
        seguimiento_alumnos=seguimiento_alumnos,
        resumen_seguimiento=resumen_seguimiento,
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


def serializar_preguntas_evaluacion(evaluacion):
    if not evaluacion or not evaluacion.id:
        return []

    return [
        {
            "id": pregunta.id,
            "orden": pregunta.orden,
            "enunciado": pregunta.enunciado,
            "tipo": pregunta.tipo,
            "retroalimentacion": pregunta.retroalimentacion or "",
            "opciones": [
                {
                    "id": opcion.id,
                    "texto": opcion.texto,
                    "es_correcta": bool(opcion.es_correcta),
                }
                for opcion in pregunta.opciones
            ],
        }
        for pregunta in evaluacion.preguntas
    ]


@profesor_bp.route("/materiales/<int:material_id>/evaluacion", methods=["GET", "POST"])
@role_required("PROFESOR")
def gestionar_evaluacion(material_id):
    _, material = profesor_material_propio_or_404(material_id)
    evaluacion = material.evaluacion
    preguntas_iniciales = serializar_preguntas_evaluacion(evaluacion)

    if request.method == "POST":
        errores = []
        titulo = request.form.get("titulo", "").strip()[:200]
        instrucciones = request.form.get("instrucciones", "").strip() or None
        intentos_raw = request.form.get("intentos_maximos", "1").strip()
        mostrar_respuestas = form_bool("mostrar_respuestas")
        activa = form_bool("activa")

        if not titulo:
            errores.append("El titulo de la evaluacion es obligatorio.")

        try:
            intentos_maximos = int(intentos_raw)
            if intentos_maximos < 1:
                raise ValueError
        except ValueError:
            intentos_maximos = 1
            errores.append("Los intentos maximos deben ser un numero entero mayor o igual a 1.")

        preguntas_raw = request.form.get("preguntas_payload", "").strip()
        preguntas_data = []
        if preguntas_raw:
            try:
                parsed = json.loads(preguntas_raw)
                if isinstance(parsed, list):
                    preguntas_data = parsed
                else:
                    errores.append("La estructura de preguntas no es valida.")
            except ValueError:
                errores.append("No se pudo interpretar el listado de preguntas.")

        preguntas_limpias = []
        for idx, item in enumerate(preguntas_data, start=1):
            if not isinstance(item, dict):
                errores.append(f"La pregunta #{idx} tiene formato invalido.")
                break

            enunciado = str(item.get("enunciado") or "").strip()
            tipo = str(item.get("tipo") or "OPCION_MULTIPLE").strip().upper()
            retroalimentacion = str(item.get("retroalimentacion") or "").strip() or None
            opciones_raw = item.get("opciones") or []

            if not enunciado:
                errores.append(f"La pregunta #{idx} debe tener un enunciado.")
                break

            if tipo not in VALID_QUESTION_TYPES:
                errores.append(f"La pregunta #{idx} tiene un tipo no permitido.")
                break

            opciones_limpias = []
            for op in opciones_raw:
                if not isinstance(op, dict):
                    continue
                texto_op = str(op.get("texto") or "").strip()[:500]
                if texto_op:
                    opciones_limpias.append({
                        "texto": texto_op,
                        "es_correcta": bool(op.get("es_correcta")),
                    })

            if len(opciones_limpias) < 2:
                errores.append(f"La pregunta #{idx} debe tener al menos 2 opciones.")
                break

            if not any(op["es_correcta"] for op in opciones_limpias):
                errores.append(f"Marca una respuesta correcta en la pregunta #{idx}.")
                break

            preguntas_limpias.append({
                "orden": idx,
                "enunciado": enunciado,
                "tipo": tipo,
                "retroalimentacion": retroalimentacion,
                "opciones": opciones_limpias,
            })

        if errores:
            for error in errores:
                flash(error, "danger")

            return render_template(
                "profesor/evaluacion_material.html",
                material=material,
                evaluacion=evaluacion,
                preguntas_iniciales=preguntas_data or preguntas_iniciales,
            )

        if evaluacion is None:
            evaluacion = Evaluacion(material_id=material.id)
            db.session.add(evaluacion)

        evaluacion.titulo = titulo
        evaluacion.instrucciones = instrucciones
        evaluacion.intentos_maximos = intentos_maximos
        evaluacion.mostrar_respuestas = mostrar_respuestas
        evaluacion.activa = activa
        db.session.flush()

        for pregunta_actual in list(evaluacion.preguntas):
            db.session.delete(pregunta_actual)
        db.session.flush()

        for p_data in preguntas_limpias:
            pregunta = PreguntaEvaluacion(
                evaluacion_id=evaluacion.id,
                orden=p_data["orden"],
                enunciado=p_data["enunciado"],
                tipo=p_data["tipo"],
                retroalimentacion=p_data["retroalimentacion"],
            )
            db.session.add(pregunta)
            db.session.flush()

            for op_data in p_data["opciones"]:
                db.session.add(
                    OpcionPregunta(
                        pregunta_id=pregunta.id,
                        texto=op_data["texto"],
                        es_correcta=op_data["es_correcta"],
                    )
                )

        db.session.commit()
        flash("Evaluación guardada correctamente.", "success")
        return redirect(url_for("profesor.detalle_material", material_id=material.id))

    return render_template(
        "profesor/evaluacion_material.html",
        material=material,
        evaluacion=evaluacion,
        preguntas_iniciales=preguntas_iniciales,
    )


@profesor_bp.route("/materiales/<int:material_id>/clonar", methods=["GET", "POST"])
@role_required("PROFESOR")
def clonar_material(material_id):
    profesor, origen = profesor_material_visible_or_404(material_id)
    mis_unidades = unidades_del_profesor(profesor.id)

    if request.method == "POST":
        unidad_id_raw = request.form.get("unidad_id", "").strip()
        unidades_validas = {u.id for u in mis_unidades}

        if not unidad_id_raw.isdigit() or int(unidad_id_raw) not in unidades_validas:
            flash("Selecciona una unidad destino válida de tus clases activas.", "danger")
            return redirect(url_for("profesor.clonar_material", material_id=origen.id))

        unidad_destino_id = int(unidad_id_raw)
        titulo_custom = request.form.get("titulo", "").strip()[:200]
        nuevo_titulo = titulo_custom or f"{origen.titulo} (Copia)"[:200]

        nuevo_material = Material(
            unidad_id=unidad_destino_id,
            profesor_id=profesor.id,
            titulo=nuevo_titulo,
            descripcion_corta=origen.descripcion_corta,
            introduccion=origen.introduccion,
            objetivo=origen.objetivo,
            metodologia_trabajo=origen.metodologia_trabajo,
            detalles_material=origen.detalles_material,
            referencias_bibliograficas=origen.referencias_bibliograficas,
            conclusion=origen.conclusion,
            estado="BORRADOR",
            alcance="TODA_LA_CLASE",
            permite_descarga=origen.permite_descarga,
            fecha_publicacion=None,
            activo=True,
        )
        db.session.add(nuevo_material)
        db.session.flush()

        upload_folder = Path(current_app.config.get("UPLOAD_FOLDER", "uploads/materiales"))
        destino_dir = upload_folder / str(nuevo_material.id)

        if origen.portada_ruta:
            src_portada = upload_folder / origen.portada_ruta
            if src_portada.is_file():
                destino_dir.mkdir(parents=True, exist_ok=True)
                nombre_portada = f"{uuid.uuid4().hex[:8]}_{secure_filename(src_portada.name)}"
                shutil.copy2(src_portada, destino_dir / nombre_portada)
                nuevo_material.portada_ruta = f"{nuevo_material.id}/{nombre_portada}"

        recurso_id_map = {}
        for recurso in origen.recursos:
            nueva_ubicacion = recurso.ubicacion
            if recurso.tipo != "ENLACE" and recurso.ubicacion:
                src_recurso = upload_folder / recurso.ubicacion
                if src_recurso.is_file():
                    destino_dir.mkdir(parents=True, exist_ok=True)
                    nombre_rec = f"{uuid.uuid4().hex[:8]}_{secure_filename(recurso.nombre_original or src_recurso.name)}"
                    shutil.copy2(src_recurso, destino_dir / nombre_rec)
                    nueva_ubicacion = f"{nuevo_material.id}/{nombre_rec}"
                else:
                    continue

            nuevo_recurso = RecursoMaterial(
                material_id=nuevo_material.id,
                tipo=recurso.tipo,
                nombre_original=recurso.nombre_original,
                ubicacion=nueva_ubicacion,
                mime_type=recurso.mime_type,
                tamanio_bytes=recurso.tamanio_bytes,
                texto_alternativo=recurso.texto_alternativo,
                descripcion=recurso.descripcion,
                orden=recurso.orden,
            )
            db.session.add(nuevo_recurso)
            db.session.flush()
            recurso_id_map[recurso.id] = nuevo_recurso.id

        for bloque in origen.bloques:
            db.session.add(
                BloqueMaterial(
                    material_id=nuevo_material.id,
                    tipo=bloque.tipo,
                    orden=bloque.orden,
                    titulo=bloque.titulo,
                    contenido_html=bloque.contenido_html,
                    recurso_id=recurso_id_map.get(bloque.recurso_id) if bloque.recurso_id else None,
                    url_externa=bloque.url_externa,
                    config_json=dict(bloque.config_json) if isinstance(bloque.config_json, dict) else None,
                )
            )

        if origen.evaluacion:
            ev_orig = origen.evaluacion
            nueva_ev = Evaluacion(
                material_id=nuevo_material.id,
                titulo=ev_orig.titulo,
                instrucciones=ev_orig.instrucciones,
                intentos_maximos=ev_orig.intentos_maximos,
                mostrar_respuestas=ev_orig.mostrar_respuestas,
                activa=ev_orig.activa,
            )
            db.session.add(nueva_ev)
            db.session.flush()

            for pregunta in ev_orig.preguntas:
                nueva_preg = PreguntaEvaluacion(
                    evaluacion_id=nueva_ev.id,
                    orden=pregunta.orden,
                    enunciado=pregunta.enunciado,
                    tipo=pregunta.tipo,
                    retroalimentacion=pregunta.retroalimentacion,
                )
                db.session.add(nueva_preg)
                db.session.flush()

                for opcion in pregunta.opciones:
                    db.session.add(
                        OpcionPregunta(
                            pregunta_id=nueva_preg.id,
                            texto=opcion.texto,
                            es_correcta=opcion.es_correcta,
                        )
                    )

        db.session.commit()
        flash("Material clonado como borrador en tu unidad destino.", "success")
        return redirect(url_for("profesor.detalle_material", material_id=nuevo_material.id))

    return render_template(
        "profesor/clonar_material.html",
        material=origen,
        mis_unidades=mis_unidades,
    )


@profesor_bp.route("/materiales/<int:material_id>/exportar")
@role_required("PROFESOR")
def exportar_material(material_id):
    _, material = profesor_material_visible_or_404(material_id)
    upload_folder = current_app.config.get("UPLOAD_FOLDER", "uploads/materiales")

    zip_buffer = exportar_material_zip_en_memoria(
        material=material,
        upload_folder=upload_folder,
    )

    nombre_base = secure_filename(material.titulo) or f"material_{material.id}"
    return send_file(
        zip_buffer,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"{nombre_base}_paquete.zip",
    )


@profesor_bp.route("/unidades/<int:unidad_id>/materiales/importar", methods=["POST"])
@role_required("PROFESOR")
def importar_material(unidad_id):
    profesor, unidad = profesor_unidad_or_404(unidad_id)
    archivo_zip = request.files.get("paquete_zip")

    if not archivo_zip or not archivo_zip.filename or not archivo_zip.filename.lower().endswith(".zip"):
        flash("Selecciona un archivo de paquete válido con extensión .zip.", "danger")
        return redirect(url_for("profesor.detalle_unidad", unidad_id=unidad.id))

    allowed_extensions = current_app.config.get(
        "ALLOWED_EXTENSIONS",
        DEFAULT_ALLOWED_EXTENSIONS,
    )

    try:
        manifest, archivos_extraidos = leer_y_validar_paquete_zip(
            file_stream=archivo_zip.stream,
            allowed_extensions=allowed_extensions,
        )
    except PackageValidationError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("profesor.detalle_unidad", unidad_id=unidad.id))

    mat_data = manifest["material"]
    nuevo_material = Material(
        unidad_id=unidad.id,
        profesor_id=profesor.id,
        titulo=str(mat_data.get("titulo") or "Material importado").strip()[:200],
        descripcion_corta=(str(mat_data.get("descripcion_corta") or "").strip()[:500] or None),
        introduccion=mat_data["introduccion"],
        objetivo=mat_data["objetivo"],
        metodologia_trabajo=mat_data["metodologia_trabajo"],
        detalles_material=mat_data["detalles_material"],
        referencias_bibliograficas=mat_data["referencias_bibliograficas"],
        conclusion=mat_data["conclusion"],
        estado="BORRADOR",
        alcance="TODA_LA_CLASE",
        permite_descarga=bool(mat_data.get("permite_descarga", False)),
        fecha_publicacion=None,
        activo=True,
    )
    db.session.add(nuevo_material)
    db.session.flush()

    upload_folder = Path(current_app.config.get("UPLOAD_FOLDER", "uploads/materiales"))
    destino_dir = upload_folder / str(nuevo_material.id)

    portada_zip = mat_data.get("portada_archivo")
    if portada_zip and portada_zip in archivos_extraidos:
        nombre_portada, _ = guardar_archivo_extraido_seguro(
            target_dir=destino_dir,
            original_name=portada_zip,
            raw_bytes=archivos_extraidos[portada_zip],
        )
        nuevo_material.portada_ruta = f"{nuevo_material.id}/{nombre_portada}"

    recurso_ref_map = {}
    for orden_idx, rec in enumerate(manifest.get("recursos", []), start=1):
        tipo_rec = str(rec.get("tipo") or "DOCUMENTO").upper()
        ubicacion = rec.get("ubicacion")
        nombre_original = str(rec.get("nombre_original") or f"recurso_{orden_idx}")[:255]
        tamanio = None

        if tipo_rec == "ENLACE":
            url = str(ubicacion or "").strip()
            if not (url.startswith("http://") or url.startswith("https://")):
                continue
            nueva_ubicacion = url[:500]
        else:
            if not ubicacion or ubicacion not in archivos_extraidos:
                continue
            nombre_guardado, tamanio = guardar_archivo_extraido_seguro(
                target_dir=destino_dir,
                original_name=nombre_original,
                raw_bytes=archivos_extraidos[ubicacion],
            )
            nueva_ubicacion = f"{nuevo_material.id}/{nombre_guardado}"
            tipo_rec = resource_type(nombre_guardado, rec.get("mime_type"))

        nuevo_recurso = RecursoMaterial(
            material_id=nuevo_material.id,
            tipo=tipo_rec,
            nombre_original=nombre_original,
            ubicacion=nueva_ubicacion,
            mime_type=(str(rec.get("mime_type") or "")[:120] or None),
            tamanio_bytes=tamanio,
            texto_alternativo=(str(rec.get("texto_alternativo") or "")[:300] or None),
            descripcion=(str(rec.get("descripcion") or "")[:500] or None),
            orden=int(rec.get("orden") or orden_idx),
        )
        db.session.add(nuevo_recurso)
        db.session.flush()
        if rec.get("ref_id") is not None:
            recurso_ref_map[rec["ref_id"]] = nuevo_recurso.id

    for orden_idx, blk in enumerate(manifest.get("bloques", []), start=1):
        tipo_blk = str(blk.get("tipo") or "").upper()
        if tipo_blk not in VALID_BLOCK_TYPES:
            continue

        raw_html = str(blk.get("contenido_html") or "")
        contenido_html = sanitizar_html(raw_html) if texto_plano(raw_html) else None
        url_ext = str(blk.get("url_externa") or "").strip()
        if url_ext and not (url_ext.startswith("http://") or url_ext.startswith("https://")):
            url_ext = ""

        cfg = blk.get("config_json")
        db.session.add(
            BloqueMaterial(
                material_id=nuevo_material.id,
                tipo=tipo_blk,
                orden=int(blk.get("orden") or orden_idx),
                titulo=(str(blk.get("titulo") or "").strip()[:200] or None),
                contenido_html=contenido_html,
                recurso_id=recurso_ref_map.get(blk.get("recurso_ref_id")),
                url_externa=(url_ext[:500] or None),
                config_json=cfg if isinstance(cfg, dict) and cfg else None,
            )
        )

    ev_data = manifest.get("evaluacion")
    if isinstance(ev_data, dict) and str(ev_data.get("titulo") or "").strip():
        intentos_max = ev_data.get("intentos_maximos", 1)
        try:
            intentos_max = max(1, int(intentos_max))
        except (TypeError, ValueError):
            intentos_max = 1

        nueva_ev = Evaluacion(
            material_id=nuevo_material.id,
            titulo=str(ev_data["titulo"]).strip()[:200],
            instrucciones=(str(ev_data.get("instrucciones") or "").strip() or None),
            intentos_maximos=intentos_max,
            mostrar_respuestas=bool(ev_data.get("mostrar_respuestas", True)),
            activa=bool(ev_data.get("activa", True)),
        )
        db.session.add(nueva_ev)
        db.session.flush()

        for p_idx, preg in enumerate(ev_data.get("preguntas", []), start=1):
            enunciado = str(preg.get("enunciado") or "").strip()
            tipo_p = str(preg.get("tipo") or "OPCION_MULTIPLE").upper()
            if not enunciado or tipo_p not in VALID_QUESTION_TYPES:
                continue

            opciones = [
                {
                    "texto": str(op.get("texto") or "").strip()[:500],
                    "es_correcta": bool(op.get("es_correcta")),
                }
                for op in (preg.get("opciones") or [])
                if isinstance(op, dict) and str(op.get("texto") or "").strip()
            ]
            if len(opciones) < 2 or not any(op["es_correcta"] for op in opciones):
                continue

            nueva_preg = PreguntaEvaluacion(
                evaluacion_id=nueva_ev.id,
                orden=int(preg.get("orden") or p_idx),
                enunciado=enunciado,
                tipo=tipo_p,
                retroalimentacion=(str(preg.get("retroalimentacion") or "").strip() or None),
            )
            db.session.add(nueva_preg)
            db.session.flush()

            for op in opciones:
                db.session.add(
                    OpcionPregunta(
                        pregunta_id=nueva_preg.id,
                        texto=op["texto"],
                        es_correcta=op["es_correcta"],
                    )
                )

    db.session.commit()
    flash("Paquete importado correctamente como borrador.", "success")
    return redirect(url_for("profesor.detalle_material", material_id=nuevo_material.id))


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