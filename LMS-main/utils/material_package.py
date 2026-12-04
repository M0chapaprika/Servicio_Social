from datetime import datetime
import io
import json
from pathlib import Path, PurePosixPath
import uuid
import xml.etree.ElementTree as ET
import zipfile

from werkzeug.utils import secure_filename

from utils.html_sanitizer import sanitizar_html, texto_plano


PACKAGE_VERSION = "1.0"
MAX_ZIP_ENTRIES = 200
MAX_IMPORT_FILE_BYTES = 50 * 1024 * 1024   # 50 MB por archivo
MAX_IMPORT_TOTAL_BYTES = 100 * 1024 * 1024  # 100 MB descomprimidos totales


class PackageValidationError(ValueError):
    """Error de validación al importar un paquete ZIP de material."""


def _is_safe_zip_member(name):
    if not name or "\x00" in name:
        return False
    if name.startswith(("/", "\\")) or ":" in name:
        return False
    normalized = name.replace("\\", "/")
    parts = PurePosixPath(normalized).parts
    if not parts:
        return False
    for part in parts:
        if part in {"..", ""}:
            return False
    return True


def construir_manifiesto_dict(material, portada_zip_path=None, recursos_zip_map=None):
    recursos_zip_map = recursos_zip_map or {}
    recursos_list = []
    for recurso in material.recursos:
        ubicacion = (
            recurso.ubicacion
            if recurso.tipo == "ENLACE"
            else recursos_zip_map.get(recurso.id)
        )
        recursos_list.append({
            "ref_id": recurso.id,
            "tipo": recurso.tipo,
            "nombre_original": recurso.nombre_original,
            "ubicacion": ubicacion,
            "mime_type": recurso.mime_type,
            "descripcion": recurso.descripcion,
            "texto_alternativo": recurso.texto_alternativo,
            "orden": recurso.orden,
        })

    bloques_list = [
        {
            "tipo": bloque.tipo,
            "orden": bloque.orden,
            "titulo": bloque.titulo,
            "contenido_html": bloque.contenido_html,
            "recurso_ref_id": bloque.recurso_id,
            "url_externa": bloque.url_externa,
            "config_json": bloque.config_json or {},
        }
        for bloque in material.bloques
    ]

    evaluacion_dict = None
    if material.evaluacion:
        ev = material.evaluacion
        evaluacion_dict = {
            "titulo": ev.titulo,
            "instrucciones": ev.instrucciones,
            "intentos_maximos": ev.intentos_maximos,
            "mostrar_respuestas": bool(ev.mostrar_respuestas),
            "activa": bool(ev.activa),
            "preguntas": [
                {
                    "orden": p.orden,
                    "enunciado": p.enunciado,
                    "tipo": p.tipo,
                    "retroalimentacion": p.retroalimentacion,
                    "opciones": [
                        {
                            "texto": op.texto,
                            "es_correcta": bool(op.es_correcta),
                        }
                        for op in p.opciones
                    ],
                }
                for p in ev.preguntas
            ],
        }

    return {
        "version": PACKAGE_VERSION,
        "exportado_en": datetime.utcnow().isoformat() + "Z",
        "material": {
            "titulo": material.titulo,
            "descripcion_corta": material.descripcion_corta,
            "introduccion": material.introduccion,
            "objetivo": material.objetivo,
            "metodologia_trabajo": material.metodologia_trabajo,
            "detalles_material": material.detalles_material,
            "referencias_bibliograficas": material.referencias_bibliograficas,
            "conclusion": material.conclusion,
            "alcance": material.alcance,
            "permite_descarga": bool(material.permite_descarga),
            "portada_archivo": portada_zip_path,
        },
        "recursos": recursos_list,
        "bloques": bloques_list,
        "evaluacion": evaluacion_dict,
    }


def generar_manifiesto_xml(manifest):
    root = ET.Element("paquete_material", {
        "version": str(manifest.get("version", PACKAGE_VERSION)),
        "exportado_en": str(manifest.get("exportado_en", "")),
    })

    mat_el = ET.SubElement(root, "material")
    mat_data = manifest.get("material", {})
    for key in [
        "titulo",
        "descripcion_corta",
        "introduccion",
        "objetivo",
        "metodologia_trabajo",
        "detalles_material",
        "referencias_bibliograficas",
        "conclusion",
        "alcance",
        "portada_archivo",
    ]:
        child = ET.SubElement(mat_el, key)
        val = mat_data.get(key)
        child.text = "" if val is None else str(val)

    pd_el = ET.SubElement(mat_el, "permite_descarga")
    pd_el.text = "true" if mat_data.get("permite_descarga") else "false"

    recursos_el = ET.SubElement(root, "recursos")
    for rec in manifest.get("recursos", []):
        r_el = ET.SubElement(recursos_el, "recurso", {
            "ref_id": str(rec.get("ref_id") or ""),
            "tipo": str(rec.get("tipo") or ""),
            "orden": str(rec.get("orden") or 1),
        })
        for key in ["nombre_original", "ubicacion", "mime_type", "descripcion", "texto_alternativo"]:
            c = ET.SubElement(r_el, key)
            val = rec.get(key)
            c.text = "" if val is None else str(val)

    bloques_el = ET.SubElement(root, "bloques")
    for blk in manifest.get("bloques", []):
        b_el = ET.SubElement(bloques_el, "bloque", {
            "tipo": str(blk.get("tipo") or "TEXTO"),
            "orden": str(blk.get("orden") or 1),
            "recurso_ref_id": str(blk.get("recurso_ref_id") or ""),
        })
        for key in ["titulo", "contenido_html", "url_externa"]:
            c = ET.SubElement(b_el, key)
            val = blk.get(key)
            c.text = "" if val is None else str(val)
        cfg_el = ET.SubElement(b_el, "config_json")
        cfg_el.text = json.dumps(blk.get("config_json") or {}, ensure_ascii=False)

    ev_data = manifest.get("evaluacion")
    if ev_data:
        ev_el = ET.SubElement(root, "evaluacion", {
            "intentos_maximos": str(ev_data.get("intentos_maximos", 1)),
            "mostrar_respuestas": "true" if ev_data.get("mostrar_respuestas", True) else "false",
            "activa": "true" if ev_data.get("activa", True) else "false",
        })
        t_el = ET.SubElement(ev_el, "titulo")
        t_el.text = str(ev_data.get("titulo") or "")
        i_el = ET.SubElement(ev_el, "instrucciones")
        i_el.text = str(ev_data.get("instrucciones") or "")

        pregs_el = ET.SubElement(ev_el, "preguntas")
        for preg in ev_data.get("preguntas", []):
            p_el = ET.SubElement(pregs_el, "pregunta", {
                "orden": str(preg.get("orden") or 1),
                "tipo": str(preg.get("tipo") or "OPCION_MULTIPLE"),
            })
            en_el = ET.SubElement(p_el, "enunciado")
            en_el.text = str(preg.get("enunciado") or "")
            fb_el = ET.SubElement(p_el, "retroalimentacion")
            fb_el.text = str(preg.get("retroalimentacion") or "")

            ops_el = ET.SubElement(p_el, "opciones")
            for op in preg.get("opciones", []):
                o_el = ET.SubElement(ops_el, "opcion", {
                    "es_correcta": "true" if op.get("es_correcta") else "false",
                })
                o_el.text = str(op.get("texto") or "")

    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def parsear_manifiesto_xml(xml_bytes):
    if b"<!DOCTYPE" in xml_bytes.upper() or b"<!ENTITY" in xml_bytes.upper():
        raise PackageValidationError("El manifiesto XML contiene declaraciones no permitidas.")

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise PackageValidationError("El archivo manifiesto.xml no es un XML válido.") from exc

    mat_el = root.find("material")
    if mat_el is None:
        raise PackageValidationError("El manifiesto XML no contiene la sección <material>.")

    def _txt(parent, tag):
        el = parent.find(tag)
        return (el.text or "").strip() if el is not None and el.text else ""

    mat_data = {
        "titulo": _txt(mat_el, "titulo"),
        "descripcion_corta": _txt(mat_el, "descripcion_corta") or None,
        "introduccion": _txt(mat_el, "introduccion"),
        "objetivo": _txt(mat_el, "objetivo"),
        "metodologia_trabajo": _txt(mat_el, "metodologia_trabajo"),
        "detalles_material": _txt(mat_el, "detalles_material"),
        "referencias_bibliograficas": _txt(mat_el, "referencias_bibliograficas"),
        "conclusion": _txt(mat_el, "conclusion"),
        "alcance": _txt(mat_el, "alcance") or "TODA_LA_CLASE",
        "permite_descarga": _txt(mat_el, "permite_descarga").lower() == "true",
        "portada_archivo": _txt(mat_el, "portada_archivo") or None,
    }

    recursos = []
    recursos_el = root.find("recursos")
    if recursos_el is not None:
        for r_el in recursos_el.findall("recurso"):
            ref_raw = r_el.attrib.get("ref_id", "")
            ord_raw = r_el.attrib.get("orden", "1")
            recursos.append({
                "ref_id": int(ref_raw) if ref_raw.isdigit() else None,
                "tipo": r_el.attrib.get("tipo", "DOCUMENTO"),
                "orden": int(ord_raw) if ord_raw.isdigit() else 1,
                "nombre_original": _txt(r_el, "nombre_original"),
                "ubicacion": _txt(r_el, "ubicacion") or None,
                "mime_type": _txt(r_el, "mime_type") or None,
                "descripcion": _txt(r_el, "descripcion") or None,
                "texto_alternativo": _txt(r_el, "texto_alternativo") or None,
            })

    bloques = []
    bloques_el = root.find("bloques")
    if bloques_el is not None:
        for b_el in bloques_el.findall("bloque"):
            ref_raw = b_el.attrib.get("recurso_ref_id", "")
            ord_raw = b_el.attrib.get("orden", "1")
            cfg_txt = _txt(b_el, "config_json")
            try:
                cfg = json.loads(cfg_txt) if cfg_txt else {}
            except ValueError:
                cfg = {}
            bloques.append({
                "tipo": b_el.attrib.get("tipo", "TEXTO"),
                "orden": int(ord_raw) if ord_raw.isdigit() else 1,
                "recurso_ref_id": int(ref_raw) if ref_raw.isdigit() else None,
                "titulo": _txt(b_el, "titulo") or None,
                "contenido_html": _txt(b_el, "contenido_html") or None,
                "url_externa": _txt(b_el, "url_externa") or None,
                "config_json": cfg if isinstance(cfg, dict) else {},
            })

    evaluacion = None
    ev_el = root.find("evaluacion")
    if ev_el is not None:
        int_raw = ev_el.attrib.get("intentos_maximos", "1")
        preguntas = []
        pregs_el = ev_el.find("preguntas")
        if pregs_el is not None:
            for p_el in pregs_el.findall("pregunta"):
                ord_raw = p_el.attrib.get("orden", "1")
                opciones = []
                ops_el = p_el.find("opciones")
                if ops_el is not None:
                    for o_el in ops_el.findall("opcion"):
                        opciones.append({
                            "texto": (o_el.text or "").strip(),
                            "es_correcta": o_el.attrib.get("es_correcta", "false").lower() == "true",
                        })
                preguntas.append({
                    "orden": int(ord_raw) if ord_raw.isdigit() else 1,
                    "tipo": p_el.attrib.get("tipo", "OPCION_MULTIPLE"),
                    "enunciado": _txt(p_el, "enunciado"),
                    "retroalimentacion": _txt(p_el, "retroalimentacion") or None,
                    "opciones": opciones,
                })
        evaluacion = {
            "titulo": _txt(ev_el, "titulo"),
            "instrucciones": _txt(ev_el, "instrucciones") or None,
            "intentos_maximos": int(int_raw) if int_raw.isdigit() else 1,
            "mostrar_respuestas": ev_el.attrib.get("mostrar_respuestas", "true").lower() == "true",
            "activa": ev_el.attrib.get("activa", "true").lower() == "true",
            "preguntas": preguntas,
        }

    return {
        "version": root.attrib.get("version", PACKAGE_VERSION),
        "material": mat_data,
        "recursos": recursos,
        "bloques": bloques,
        "evaluacion": evaluacion,
    }


def exportar_material_zip_en_memoria(material, upload_folder):
    upload_base = Path(upload_folder)
    buffer = io.BytesIO()

    portada_zip_path = None
    recursos_zip_map = {}

    with zipfile.ZipFile(buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        if material.portada_ruta:
            portada_src = upload_base / material.portada_ruta
            if portada_src.is_file():
                portada_zip_path = f"recursos/portada_{portada_src.name}"
                zf.write(portada_src, arcname=portada_zip_path)

        for recurso in material.recursos:
            if recurso.tipo == "ENLACE" or not recurso.ubicacion:
                continue
            recurso_src = upload_base / recurso.ubicacion
            if recurso_src.is_file():
                zip_path = f"recursos/{recurso.id}_{recurso_src.name}"
                zf.write(recurso_src, arcname=zip_path)
                recursos_zip_map[recurso.id] = zip_path

        manifest = construir_manifiesto_dict(
            material=material,
            portada_zip_path=portada_zip_path,
            recursos_zip_map=recursos_zip_map,
        )

        zf.writestr(
            "manifiesto.json",
            json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8"),
        )
        zf.writestr(
            "manifiesto.xml",
            generar_manifiesto_xml(manifest),
        )

    buffer.seek(0)
    return buffer


def leer_y_validar_paquete_zip(file_stream, allowed_extensions):
    """
    Valida seguridad (zip-slip, límites de tamaño/entradas, extensiones permitidas)
    y retorna (manifest_dict, archivos_bytes_por_ruta).
    """
    try:
        zf = zipfile.ZipFile(file_stream, mode="r")
    except zipfile.BadZipFile as exc:
        raise PackageValidationError("El archivo seleccionado no es un paquete .zip válido.") from exc

    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_ENTRIES:
            raise PackageValidationError("El paquete .zip excede el número máximo de archivos permitidos.")

        total_size = 0
        nombres = {}
        for info in infos:
            if not _is_safe_zip_member(info.filename):
                raise PackageValidationError("El paquete .zip contiene rutas no seguras (path traversal bloqueado).")

            if info.is_dir():
                continue

            if info.file_size > MAX_IMPORT_FILE_BYTES:
                raise PackageValidationError(
                    f"El archivo '{info.filename}' excede el tamaño máximo permitido (50 MB)."
                )

            total_size += info.file_size
            if total_size > MAX_IMPORT_TOTAL_BYTES:
                raise PackageValidationError(
                    "El contenido descomprimido del paquete .zip excede el límite permitido (100 MB)."
                )

            norm_name = info.filename.replace("\\", "/")
            nombres[norm_name] = info

        manifest = None
        if "manifiesto.json" in nombres:
            try:
                raw = zf.read(nombres["manifiesto.json"])
                manifest = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, ValueError) as exc:
                raise PackageValidationError("El archivo manifiesto.json está dañado o no es JSON válido.") from exc
        elif "manifiesto.xml" in nombres:
            raw = zf.read(nombres["manifiesto.xml"])
            manifest = parsear_manifiesto_xml(raw)
        else:
            raise PackageValidationError("El paquete .zip no contiene manifiesto.json ni manifiesto.xml.")

        if not isinstance(manifest, dict) or not isinstance(manifest.get("material"), dict):
            raise PackageValidationError("La estructura del manifiesto no es válida.")

        mat = manifest["material"]
        if not str(mat.get("titulo") or "").strip():
            raise PackageValidationError("El manifiesto no incluye el título del material.")

        uskov_req = [
            "introduccion",
            "objetivo",
            "metodologia_trabajo",
            "detalles_material",
            "referencias_bibliograficas",
            "conclusion",
        ]
        for campo in uskov_req:
            if not texto_plano(mat.get(campo, "")):
                raise PackageValidationError(
                    f"El manifiesto no contiene contenido válido para la sección '{campo}'."
                )
            mat[campo] = sanitizar_html(mat[campo])

        # Extraer archivos válidos de recursos/
        archivos_extraidos = {}
        for norm_name, info in nombres.items():
            if not norm_name.startswith("recursos/"):
                continue
            filename = Path(norm_name).name
            if not filename or "." not in filename:
                raise PackageValidationError(f"El archivo '{norm_name}' no tiene una extensión válida.")
            ext = filename.rsplit(".", 1)[1].lower()
            if ext not in allowed_extensions:
                raise PackageValidationError(
                    f"El archivo '{filename}' tiene una extensión no permitida (.{ext})."
                )
            archivos_extraidos[norm_name] = zf.read(info)

        return manifest, archivos_extraidos


def guardar_archivo_extraido_seguro(target_dir, original_name, raw_bytes):
    target_path = Path(target_dir)
    target_path.mkdir(parents=True, exist_ok=True)

    safe_base = secure_filename(Path(original_name).name)
    if not safe_base:
        raise PackageValidationError("Nombre de archivo inválido en el paquete.")

    nombre_final = f"{uuid.uuid4().hex[:8]}_{safe_base}"
    destino = (target_path / nombre_final).resolve()
    if not destino.is_relative_to(target_path.resolve()):
        raise PackageValidationError("Ruta de destino fuera de la carpeta permitida.")

    destino.write_bytes(raw_bytes)
    return nombre_final, len(raw_bytes)
