INSERT INTO roles (nombre, descripcion) VALUES
    ('ADMINISTRADOR', 'Gestiona usuarios, materias, clases y asignaciones'),
    ('PROFESOR',       'Crea y publica materiales educativos'),
    ('ALUMNO',         'Consulta los materiales educativos asignados')
ON CONFLICT (nombre) DO NOTHING;
