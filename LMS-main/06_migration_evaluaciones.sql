-- ============================================================
-- LMS UPQ - Migración idempotente: módulo de Evaluaciones
-- Tablas: evaluaciones, preguntas_evaluacion, opciones_pregunta,
--         intentos_evaluacion + ENUM tipo_pregunta
-- Ejecutar contra una base de datos PostgreSQL existente:
--   psql -U <usuario> -d lms_upq -f 06_migration_evaluaciones.sql
-- ============================================================

BEGIN;

DO $$ BEGIN
    CREATE TYPE tipo_pregunta AS ENUM ('OPCION_MULTIPLE', 'VERDADERO_FALSO');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS evaluaciones (
    id                  BIGSERIAL PRIMARY KEY,
    material_id         BIGINT NOT NULL UNIQUE REFERENCES materiales(id) ON DELETE CASCADE ON UPDATE CASCADE,
    titulo              VARCHAR(200) NOT NULL,
    instrucciones       TEXT,
    intentos_maximos    INTEGER NOT NULL DEFAULT 1,
    mostrar_respuestas  BOOLEAN NOT NULL DEFAULT TRUE,
    activa              BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en           TIMESTAMP NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_evaluaciones_intentos CHECK (intentos_maximos >= 1)
);

CREATE TABLE IF NOT EXISTS preguntas_evaluacion (
    id                  BIGSERIAL PRIMARY KEY,
    evaluacion_id       BIGINT NOT NULL REFERENCES evaluaciones(id) ON DELETE CASCADE ON UPDATE CASCADE,
    orden               INTEGER NOT NULL DEFAULT 1,
    enunciado           TEXT NOT NULL,
    tipo                tipo_pregunta NOT NULL DEFAULT 'OPCION_MULTIPLE',
    retroalimentacion   TEXT
);

CREATE INDEX IF NOT EXISTS idx_preguntas_evaluacion ON preguntas_evaluacion (evaluacion_id, orden);

CREATE TABLE IF NOT EXISTS opciones_pregunta (
    id                  BIGSERIAL PRIMARY KEY,
    pregunta_id         BIGINT NOT NULL REFERENCES preguntas_evaluacion(id) ON DELETE CASCADE ON UPDATE CASCADE,
    texto               VARCHAR(500) NOT NULL,
    es_correcta         BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE INDEX IF NOT EXISTS idx_opciones_pregunta ON opciones_pregunta (pregunta_id);

CREATE TABLE IF NOT EXISTS intentos_evaluacion (
    id                  BIGSERIAL PRIMARY KEY,
    evaluacion_id       BIGINT NOT NULL REFERENCES evaluaciones(id) ON DELETE CASCADE ON UPDATE CASCADE,
    alumno_id           BIGINT NOT NULL REFERENCES alumnos(id) ON DELETE CASCADE ON UPDATE CASCADE,
    numero_intento      INTEGER NOT NULL DEFAULT 1,
    calificacion        NUMERIC(5, 2) NOT NULL DEFAULT 0,
    respuestas_json     JSONB,
    realizado_en        TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_intentos_evaluacion_alumno ON intentos_evaluacion (evaluacion_id, alumno_id);

COMMIT;
