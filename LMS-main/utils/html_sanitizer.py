import re
from urllib.parse import parse_qs, urlparse

import bleach


ALLOWED_TAGS = [
    "p",
    "br",
    "strong",
    "em",
    "u",
    "ul",
    "ol",
    "li",
    "h3",
    "h4",
    "blockquote",
    "code",
    "pre",
    "a",
]

ALLOWED_ATTRIBUTES = {
    "a": ["href", "title", "target", "rel"],
}

ALLOWED_PROTOCOLS = ["http", "https", "mailto"]


def sanitizar_html(texto):
    """Limpia HTML permitiendo únicamente etiquetas y atributos seguros."""
    if not texto:
        return ""

    return bleach.clean(
        str(texto),
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        protocols=ALLOWED_PROTOCOLS,
        strip=True,
    ).strip()


def texto_plano(texto):
    """Extrae el texto visible sin etiquetas HTML para validar campos vacíos."""
    if not texto:
        return ""

    return bleach.clean(str(texto), tags=[], strip=True).strip()


_YOUTUBE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{6,20}$")
_VIMEO_ID_RE = re.compile(r"^\d{5,20}$")


def obtener_embed_url(url):
    """Convierte URLs válidas de YouTube o Vimeo a su URL segura de iframe embed."""
    if not url:
        return None

    try:
        parsed = urlparse(str(url).strip())
    except ValueError:
        return None

    if parsed.scheme not in {"http", "https"}:
        return None

    host = (parsed.netloc or "").lower()
    path = (parsed.path or "").strip("/")

    if host in {"youtube.com", "www.youtube.com", "m.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"}:
        video_id = None
        if path == "watch":
            video_id = parse_qs(parsed.query).get("v", [None])[0]
        elif path.startswith("embed/"):
            video_id = path.split("/", 1)[1].split("/", 1)[0]
        elif path.startswith("shorts/"):
            video_id = path.split("/", 1)[1].split("/", 1)[0]

        if video_id and _YOUTUBE_ID_RE.match(video_id):
            return f"https://www.youtube.com/embed/{video_id}"

    if host in {"youtu.be", "www.youtu.be"}:
        video_id = path.split("/", 1)[0]
        if video_id and _YOUTUBE_ID_RE.match(video_id):
            return f"https://www.youtube.com/embed/{video_id}"

    if host in {"vimeo.com", "www.vimeo.com", "player.vimeo.com"}:
        parts = [p for p in path.split("/") if p]
        video_id = None
        if host == "player.vimeo.com" and len(parts) >= 2 and parts[0] == "video":
            video_id = parts[1]
        elif parts:
            video_id = parts[-1]

        if video_id and _VIMEO_ID_RE.match(video_id):
            return f"https://player.vimeo.com/video/{video_id}"

    return None
