import io
import json
from pathlib import Path
import zipfile

from extensions import db
from models import (
    Alumno,
    BloqueMaterial,
    ConsultaMaterial,
    Evaluacion,
    IntentoEvaluacion,
    Material,
    MaterialAlumno,
    OpcionPregunta,
    PreguntaEvaluacion,
    RecursoMaterial,
    Usuario,
)
from tests.conftest import login_as


def _crear_material_base(unidad_id, profesor_id, alcance="TODA_LA_CLASE", estado="PUBLICADO"):
    mat = Material(
        unidad_id=unidad_id,
        profesor_id=profesor_id,
        titulo="Material de prueba",
        introduccion="<p>Introducción suficiente para prueba.</p>",
        objetivo="<p>Objetivo claro de aprendizaje.</p>",
        metodologia_trabajo="<p>Metodología paso a paso.</p>",
        detalles_material="<p>Desarrollo del tema principal.</p>",
        referencias_bibliograficas="<p>Referencia APA 2026.</p>",
        conclusion="<p>Conclusión final del tema.</p>",
        estado=estado,
        alcance=alcance,
        permite_descarga=True,
        activo=True,
    )
    db.session.add(mat)
    db.session.commit()
    return mat


def test_restriccion_roles_alumno(client, seed_data):
    login_as(client, seed_data["u_alum_1"])

    resp_prof = client.get("/profesor/dashboard")
    resp_admin = client.get("/admin/dashboard")

    assert resp_prof.status_code == 403
    assert resp_admin.status_code == 403


def test_proteccion_idor_profesor_ajeno(app, client, seed_data):
    unidad = seed_data["unidad"]
    prof_a = seed_data["prof_a"]

    mat = _crear_material_base(unidad.id, prof_a.id)
    upload_dir = Path(app.config["UPLOAD_FOLDER"]) / str(mat.id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    archivo = upload_dir / "secreto.txt"
    archivo.write_text("contenido privado", encoding="utf-8")

    recurso = RecursoMaterial(
        material_id=mat.id,
        tipo="DOCUMENTO",
        nombre_original="secreto.txt",
        ubicacion=f"{mat.id}/secreto.txt",
        orden=1,
    )
    db.session.add(recurso)
    db.session.commit()

    login_as(client, seed_data["u_prof_b"])

    resp_detalle = client.get(f"/profesor/materiales/{mat.id}")
    resp_archivo = client.get(f"/profesor/uploads/{mat.id}/secreto.txt")

    assert resp_detalle.status_code == 403
    assert resp_archivo.status_code == 403


def test_alcance_alumnos_seleccionados(client, seed_data):
    unidad = seed_data["unidad"]
    prof_a = seed_data["prof_a"]
    alum_1 = seed_data["alum_1"]

    mat = _crear_material_base(
        unidad.id,
        prof_a.id,
        alcance="ALUMNOS_SELECCIONADOS",
        estado="PUBLICADO",
    )
    db.session.add(MaterialAlumno(material_id=mat.id, alumno_id=alum_1.id))
    db.session.commit()

    login_as(client, seed_data["u_alum_1"])
    assert client.get(f"/alumno/materiales/{mat.id}").status_code == 200

    login_as(client, seed_data["u_alum_2"])
    assert client.get(f"/alumno/materiales/{mat.id}").status_code == 403


def test_sanitizacion_html_en_uskov_y_bloques(client, seed_data):
    unidad = seed_data["unidad"]
    login_as(client, seed_data["u_prof_a"])

    bloques = [
        {
            "tipo": "TEXTO",
            "orden": 1,
            "titulo": "Bloque seguro",
            "contenido_html": "<p>Texto <strong>válido</strong><script>alert('xss')</script></p>",
            "recurso_id": None,
            "file_field": None,
            "url_externa": "",
            "config_json": {},
        }
    ]

    resp = client.post(
        f"/profesor/unidades/{unidad.id}/materiales/nuevo",
        data={
            "titulo": "Material XSS",
            "descripcion_corta": "Prueba",
            "introduccion": "<p>Intro segura</p><script>alert(1)</script>",
            "objetivo": "<p>Objetivo seguro con suficiente longitud</p>",
            "metodologia_trabajo": "<p>Metodología segura con texto suficiente</p>",
            "detalles_material": "<p>Detalles seguros con texto suficiente</p>",
            "referencias_bibliograficas": "<p>Referencias APA</p>",
            "conclusion": "<p>Conclusión segura con texto suficiente</p>",
            "alcance": "TODA_LA_CLASE",
            "accion": "publicar",
            "bloques_payload": json.dumps(bloques),
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302

    mat = Material.query.filter_by(titulo="Material XSS").first()
    assert mat is not None
    assert "<script>" not in mat.introduccion
    assert "<p>Intro segura</p>" in mat.introduccion
    assert len(mat.bloques) == 1
    assert "<script>" not in mat.bloques[0].contenido_html
    assert "<strong>válido</strong>" in mat.bloques[0].contenido_html


def test_envio_y_autocalificacion_evaluacion(client, seed_data):
    unidad = seed_data["unidad"]
    prof_a = seed_data["prof_a"]
    alum_1 = seed_data["alum_1"]

    mat = _crear_material_base(unidad.id, prof_a.id)
    ev = Evaluacion(
        material_id=mat.id,
        titulo="Quiz Unidad 1",
        intentos_maximos=1,
        mostrar_respuestas=True,
        activa=True,
    )
    db.session.add(ev)
    db.session.flush()

    p1 = PreguntaEvaluacion(evaluacion_id=ev.id, orden=1, enunciado="2+2?", tipo="OPCION_MULTIPLE")
    p2 = PreguntaEvaluacion(evaluacion_id=ev.id, orden=2, enunciado="¿Python es tipado dinámico?", tipo="VERDADERO_FALSO")
    db.session.add_all([p1, p2])
    db.session.flush()

    o1_ok = OpcionPregunta(pregunta_id=p1.id, texto="4", es_correcta=True)
    o1_bad = OpcionPregunta(pregunta_id=p1.id, texto="5", es_correcta=False)
    o2_ok = OpcionPregunta(pregunta_id=p2.id, texto="Verdadero", es_correcta=True)
    o2_bad = OpcionPregunta(pregunta_id=p2.id, texto="Falso", es_correcta=False)
    db.session.add_all([o1_ok, o1_bad, o2_ok, o2_bad])
    db.session.commit()

    login_as(client, seed_data["u_alum_1"])

    resp = client.post(
        f"/alumno/materiales/{mat.id}/evaluacion/enviar",
        data={
            f"pregunta_{p1.id}": str(o1_ok.id),
            f"pregunta_{p2.id}": str(o2_bad.id),
        },
        follow_redirects=False,
    )
    assert resp.status_code == 302

    intentos = IntentoEvaluacion.query.filter_by(evaluacion_id=ev.id, alumno_id=alum_1.id).all()
    assert len(intentos) == 1
    assert float(intentos[0].calificacion) == 50.00

    # Segundo intento excede intentos_maximos=1, por lo tanto no debe crear nuevo intento
    client.post(
        f"/alumno/materiales/{mat.id}/evaluacion/enviar",
        data={
            f"pregunta_{p1.id}": str(o1_ok.id),
            f"pregunta_{p2.id}": str(o2_ok.id),
        },
        follow_redirects=False,
    )
    assert IntentoEvaluacion.query.filter_by(evaluacion_id=ev.id, alumno_id=alum_1.id).count() == 1


def test_creacion_edicion_material_bloques_y_enlaces(client, seed_data):
    unidad = seed_data["unidad"]
    login_as(client, seed_data["u_prof_a"])

    bloques_v1 = [
        {
            "tipo": "TEXTO",
            "orden": 1,
            "titulo": "Bloque inicial",
            "contenido_html": "<p>Contenido modular 1</p>",
            "recurso_id": None,
            "file_field": None,
            "url_externa": "",
            "config_json": {},
        },
        {
            "tipo": "VIDEO",
            "orden": 2,
            "titulo": "Video YouTube",
            "contenido_html": "<p>Ver video</p>",
            "recurso_id": None,
            "file_field": None,
            "url_externa": "https://youtu.be/dQw4w9WgXcQ",
            "config_json": {},
        },
    ]

    resp_create = client.post(
        f"/profesor/unidades/{unidad.id}/materiales/nuevo",
        data={
            "titulo": "Material Modular",
            "descripcion_corta": "Resumen modular",
            "introduccion": "<p>Introducción modular completa para pruebas.</p>",
            "objetivo": "<p>Objetivo modular completo para pruebas.</p>",
            "metodologia_trabajo": "<p>Metodología modular completa para pruebas.</p>",
            "detalles_material": "<p>Detalles modulares completos para pruebas.</p>",
            "referencias_bibliograficas": "<p>Referencias APA 2026.</p>",
            "conclusion": "<p>Conclusión modular completa para pruebas.</p>",
            "alcance": "TODA_LA_CLASE",
            "accion": "publicar",
            "enlaces_url": ["https://docs.python.org/3/"],
            "enlaces_titulo": ["Documentación Python"],
            "bloques_payload": json.dumps(bloques_v1),
        },
        follow_redirects=False,
    )
    assert resp_create.status_code == 302

    mat = Material.query.filter_by(titulo="Material Modular").first()
    assert mat is not None
    assert len(mat.bloques) == 2
    assert any(r.tipo == "ENLACE" and r.ubicacion == "https://docs.python.org/3/" for r in mat.recursos)

    # Edición cambiando título y bloques
    bloques_v2 = [bloques_v1[0]]
    resp_edit = client.post(
        f"/profesor/materiales/{mat.id}/editar",
        data={
            "titulo": "Material Modular Editado",
            "descripcion_corta": "Resumen editado",
            "introduccion": "<p>Introducción editada completa.</p>",
            "objetivo": "<p>Objetivo editado completo.</p>",
            "metodologia_trabajo": "<p>Metodología editada completa.</p>",
            "detalles_material": "<p>Detalles editados completos.</p>",
            "referencias_bibliograficas": "<p>Referencias APA 2026.</p>",
            "conclusion": "<p>Conclusión editada completa.</p>",
            "alcance": "TODA_LA_CLASE",
            "accion": "publicar",
            "bloques_payload": json.dumps(bloques_v2),
        },
        follow_redirects=False,
    )
    assert resp_edit.status_code == 302
    db.session.refresh(mat)
    assert mat.titulo == "Material Modular Editado"
    assert len(mat.bloques) == 1


def test_vista_alumno_bloques_y_evaluacion(client, seed_data):
    unidad = seed_data["unidad"]
    prof_a = seed_data["prof_a"]
    alum_1 = seed_data["alum_1"]

    mat = _crear_material_base(unidad.id, prof_a.id)
    db.session.add(
        BloqueMaterial(
            material_id=mat.id,
            tipo="VIDEO",
            orden=1,
            titulo="Video de apoyo",
            url_externa="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        )
    )
    ev = Evaluacion(material_id=mat.id, titulo="Autoevaluación 1", intentos_maximos=2, activa=True)
    db.session.add(ev)
    db.session.flush()
    preg = PreguntaEvaluacion(evaluacion_id=ev.id, orden=1, enunciado="¿Pregunta 1?", tipo="VERDADERO_FALSO")
    db.session.add(preg)
    db.session.flush()
    db.session.add_all([
        OpcionPregunta(pregunta_id=preg.id, texto="Verdadero", es_correcta=True),
        OpcionPregunta(pregunta_id=preg.id, texto="Falso", es_correcta=False),
    ])
    db.session.commit()

    login_as(client, seed_data["u_alum_1"])
    resp = client.get(f"/alumno/materiales/{mat.id}")
    assert resp.status_code == 200
    html = resp.get_data(as_text=True)
    assert "https://www.youtube.com/embed/dQw4w9WgXcQ" in html
    assert "Autoevaluación 1" in html
    assert "Modo lección" in html
    assert ConsultaMaterial.query.filter_by(material_id=mat.id, alumno_id=alum_1.id).count() == 1


def test_clonacion_y_exportacion_importacion_zip(app, client, seed_data):
    unidad = seed_data["unidad"]
    prof_a = seed_data["prof_a"]

    mat = _crear_material_base(unidad.id, prof_a.id)
    upload_dir = Path(app.config["UPLOAD_FOLDER"]) / str(mat.id)
    upload_dir.mkdir(parents=True, exist_ok=True)
    (upload_dir / "apuntes.txt").write_text("Apuntes de clase", encoding="utf-8")

    rec = RecursoMaterial(
        material_id=mat.id,
        tipo="DOCUMENTO",
        nombre_original="apuntes.txt",
        ubicacion=f"{mat.id}/apuntes.txt",
        orden=1,
    )
    db.session.add(rec)
    db.session.flush()
    db.session.add(
        BloqueMaterial(
            material_id=mat.id,
            tipo="DOCUMENTO",
            orden=1,
            titulo="Guía PDF/TXT",
            recurso_id=rec.id,
        )
    )
    db.session.commit()

    login_as(client, seed_data["u_prof_a"])

    # 1. Clonar
    resp_clone = client.post(
        f"/profesor/materiales/{mat.id}/clonar",
        data={"unidad_id": str(unidad.id), "titulo": "Copia Clonada"},
        follow_redirects=False,
    )
    assert resp_clone.status_code == 302
    clon = Material.query.filter_by(titulo="Copia Clonada").first()
    assert clon is not None
    assert clon.estado == "BORRADOR"
    assert len(clon.bloques) == 1
    assert len(clon.recursos) == 1
    assert (Path(app.config["UPLOAD_FOLDER"]) / clon.recursos[0].ubicacion).is_file()

    # 2. Exportar ZIP
    resp_export = client.get(f"/profesor/materiales/{mat.id}/exportar")
    assert resp_export.status_code == 200
    zip_bytes = resp_export.data
    with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
        assert "manifiesto.json" in zf.namelist()
        assert "manifiesto.xml" in zf.namelist()

    # 3. Importar ZIP
    resp_import = client.post(
        f"/profesor/unidades/{unidad.id}/materiales/importar",
        data={"paquete_zip": (io.BytesIO(zip_bytes), "paquete.zip")},
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert resp_import.status_code == 302
    assert Material.query.filter_by(unidad_id=unidad.id).count() == 3


def test_importacion_masiva_csv_admin(client, seed_data):
    login_as(client, seed_data["u_admin"])

    resp_tpl = client.get("/admin/usuarios/alumnos/plantilla-csv")
    assert resp_tpl.status_code == 200
    assert "carrera_clave" in resp_tpl.get_data(as_text=True)

    csv_data = (
        "nombre,apellido_paterno,apellido_materno,correo,identificador,carrera_clave,cuatrimestre,password\n"
        "Elena,Mendez,Cruz,elena.mendez@upq.edu.mx,20269901,ISC,2,\n"
        "Duplicado,Error,,alum1@upq.edu.mx,20269902,ISC,2,\n"
        "CarreraMala,Error,,badcarrera@upq.edu.mx,20269903,NOEXISTE,2,\n"
    ).encode("utf-8")

    resp_imp = client.post(
        "/admin/usuarios/alumnos/importar-csv",
        data={"archivo_csv": (io.BytesIO(csv_data), "alumnos.csv")},
        content_type="multipart/form-data",
        follow_redirects=False,
    )
    assert resp_imp.status_code == 302

    creado = Usuario.query.filter_by(correo="elena.mendez@upq.edu.mx").first()
    assert creado is not None
    assert Alumno.query.filter_by(matricula="20269901").first() is not None
    assert Usuario.query.filter_by(correo="badcarrera@upq.edu.mx").first() is None