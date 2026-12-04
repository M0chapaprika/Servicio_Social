-- ============================================================
-- LMS UPQ - Migración idempotente: bloques modulares de material
-- Patrón de Composición (bloques_material + ENUM tipo_bloque)
-- Ejecutar contra una base de datos PostgreSQL existente:
--   psql -U <usuario> -d lms_upq -f 05_migration_bloques.sql
-- ============================================================

BEGIN;

DO $$ BEGIN
    CREATE TYPE tipo_bloque AS ENUM (
        'TEXTO',
        'IMAGEN',
        'VIDEO',
        'AUDIO',
        'DOCUMENTO',
        'ENLACE',
        'DOS_COLUMNAS'
    );
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

CREATE TABLE IF NOT EXISTS bloques_material (
    id                  BIGSERIAL PRIMARY KEY,
    material_id         BIGINT NOT NULL REFERENCES materiales(id) ON DELETE CASCADE ON UPDATE CASCADE,
    tipo                tipo_bloque NOT NULL,
    orden               INTEGER NOT NULL DEFAULT 1,
    titulo              VARCHAR(200),
    contenido_html      TEXT,
    recurso_id          BIGINT REFERENCES recursos_material(id) ON DELETE SET NULL ON UPDATE CASCADE,
    url_externa         VARCHAR(500),
    config_json         JSONB
);

CREATE INDEX IF NOT EXISTS idx_bloques_material ON bloques_material (material_id);
CREATE INDEX IF NOT EXISTS idx_bloques_orden ON bloques_material (material_id, orden);
CREATE INDEX IF NOT EXISTS idx_bloques_recurso ON bloques_material (recurso_id);

COMMIT;
