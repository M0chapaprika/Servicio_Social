from datetime import date
import sys
from pathlib import Path

import pytest
from sqlalchemy import BigInteger, SmallInteger
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles
from werkzeug.security import generate_password_hash

# Asegurar que LMS-main esté en sys.path
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


@compiles(BigInteger, "sqlite")
def _compile_bigint_sqlite(type_, compiler, **kw):
    return "INTEGER"


@compiles(SmallInteger, "sqlite")
def _compile_smallint_sqlite(type_, compiler, **kw):
    return "INTEGER"


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"


from app import create_app
from config import TestingConfig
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


@pytest.fixture()
def app(tmp_path):
    class LocalTestConfig(TestingConfig):
        UPLOAD_FOLDER = str(tmp_path / "uploads")

    application = create_app(LocalTestConfig)

    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def seed_data(app):
    rol_admin = Rol(nombre="ADMINISTRADOR", descripcion="Admin")
    rol_prof = Rol(nombre="PROFESOR", descripcion="Profesor")
    rol_alum = Rol(nombre="ALUMNO", descripcion="Alumno")
    db.session.add_all([rol_admin, rol_prof, rol_alum])

    carrera = Carrera(clave="ISC", nombre="Ingeniería en Sistemas", activa=True)
    periodo = PeriodoAcademico(
        nombre="2026-1",
        fecha_inicio=date(2026, 1, 1),
        fecha_fin=date(2026, 6, 30),
        activo=True,
    )
    materia = Materia(clave="MAT101", nombre="Programación", activa=True)
    db.session.add_all([carrera, periodo, materia])
    db.session.flush()

    clase = Clase(
        materia_id=materia.id,
        periodo_id=periodo.id,
        codigo_clase="MAT101-A",
        nombre_grupo="A",
        activa=True,
    )
    db.session.add(clase)
    db.session.flush()

    unidad = Unidad(clase_id=clase.id, titulo="Unidad 1", orden=1, activa=True)
    db.session.add(unidad)

    pw = generate_password_hash("Password123!")

    u_admin = Usuario(
        rol_id=rol_admin.id,
        nombre="Admin",
        apellido_paterno="UPQ",
        correo="admin@upq.edu.mx",
        password_hash=pw,
        activo=True,
    )
    u_prof_a = Usuario(
        rol_id=rol_prof.id,
        nombre="Ana",
        apellido_paterno="Prof",
        correo="profa@upq.edu.mx",
        password_hash=pw,
        activo=True,
    )
    u_prof_b = Usuario(
        rol_id=rol_prof.id,
        nombre="Beto",
        apellido_paterno="Otro",
        correo="profb@upq.edu.mx",
        password_hash=pw,
        activo=True,
    )
    u_alum_1 = Usuario(
        rol_id=rol_alum.id,
        nombre="Carlos",
        apellido_paterno="Uno",
        correo="alum1@upq.edu.mx",
        password_hash=pw,
        activo=True,
    )
    u_alum_2 = Usuario(
        rol_id=rol_alum.id,
        nombre="Diana",
        apellido_paterno="Dos",
        correo="alum2@upq.edu.mx",
        password_hash=pw,
        activo=True,
    )
    db.session.add_all([u_admin, u_prof_a, u_prof_b, u_alum_1, u_alum_2])
    db.session.flush()

    prof_a = Profesor(usuario_id=u_prof_a.id, numero_empleado="EMP-A")
    prof_b = Profesor(usuario_id=u_prof_b.id, numero_empleado="EMP-B")
    alum_1 = Alumno(
        usuario_id=u_alum_1.id,
        carrera_id=carrera.id,
        matricula="20260001",
        cuatrimestre=1,
    )
    alum_2 = Alumno(
        usuario_id=u_alum_2.id,
        carrera_id=carrera.id,
        matricula="20260002",
        cuatrimestre=1,
    )
    db.session.add_all([prof_a, prof_b, alum_1, alum_2])
    db.session.flush()

    db.session.add(ClaseProfesor(clase_id=clase.id, profesor_id=prof_a.id, es_titular=True))
    db.session.add(Inscripcion(clase_id=clase.id, alumno_id=alum_1.id, estado="ACTIVO"))
    db.session.add(Inscripcion(clase_id=clase.id, alumno_id=alum_2.id, estado="ACTIVO"))
    db.session.commit()

    return {
        "clase": clase,
        "unidad": unidad,
        "carrera": carrera,
        "prof_a": prof_a,
        "prof_b": prof_b,
        "alum_1": alum_1,
        "alum_2": alum_2,
        "u_admin": u_admin,
        "u_prof_a": u_prof_a,
        "u_prof_b": u_prof_b,
        "u_alum_1": u_alum_1,
        "u_alum_2": u_alum_2,
    }


def login_as(client, usuario):
    from flask import g
    g.pop("_login_user", None)
    with client.session_transaction() as sess:
        sess.clear()
        sess["_user_id"] = str(usuario.id)
        sess["_fresh"] = True
