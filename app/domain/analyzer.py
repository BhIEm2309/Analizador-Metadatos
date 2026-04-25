import io
import os
from collections import Counter
from typing import Any, Dict, Tuple

import fitz
import magic
from PIL import ExifTags, Image

from app.domain.models import AnalysisResult


_ALLOWED_TYPES = {
    "image/jpeg": {".jpg", ".jpeg"},
    "image/png": {".png"},
    "application/pdf": {".pdf"},
}


def analyze_file(file_bytes: bytes, filename: str) -> AnalysisResult:
    mime_detector = magic.Magic(mime=True)
    detected_type = mime_detector.from_buffer(file_bytes)
    extension = os.path.splitext(filename.lower())[1]

    is_supported = detected_type in _ALLOWED_TYPES
    extension_matches = extension in _ALLOWED_TYPES.get(detected_type, set())
    is_secure = is_supported and extension_matches

    metadata: Dict[str, Any] = {}

    if detected_type in {"image/jpeg", "image/png"}:
        metadata = _extract_image_metadata(file_bytes)
    elif detected_type == "application/pdf":
        metadata = _extract_pdf_metadata(file_bytes)

    note = None
    if not is_supported:
        note = "Tipo de archivo no soportado para analisis"
    elif not extension_matches:
        note = "La extension del archivo no coincide con su contenido real"

    virus_detected = not is_secure
    virus_reason = note or "No se detectaron indicadores de archivo malicioso"

    return AnalysisResult(
        filename=filename,
        detected_mime=detected_type,
        is_secure=is_secure,
        virus_detected=virus_detected,
        virus_reason=virus_reason,
        metadata=metadata,
        security_notes=note,
    )


def _extract_image_metadata(file_bytes: bytes) -> Dict[str, Any]:
    with Image.open(io.BytesIO(file_bytes)) as image:
        exif_map: Dict[str, Any] = {}
        raw_exif = image.getexif()

        for tag, value in raw_exif.items():
            key = ExifTags.TAGS.get(tag, str(tag))
            exif_map[key] = value

        dominant_colors = _dominant_colors(image)

        return {
            "format": image.format,
            "dimensions": {"width": image.width, "height": image.height},
            "camera_model": exif_map.get("Model"),
            "has_gps": "GPSInfo" in exif_map,
            "dominant_colors": dominant_colors,
        }


def _dominant_colors(image: Image.Image, top_n: int = 3) -> Dict[str, int]:
    reduced = image.convert("RGB").resize((80, 80))
    pixels = list(reduced.getdata())
    counter: Counter[Tuple[int, int, int]] = Counter(pixels)

    colors: Dict[str, int] = {}
    for color, count in counter.most_common(top_n):
        colors[f"rgb({color[0]},{color[1]},{color[2]})"] = count
    return colors


def _extract_pdf_metadata(file_bytes: bytes) -> Dict[str, Any]:
    with fitz.open(stream=file_bytes, filetype="pdf") as document:
        meta = document.metadata or {}
        fmt = meta.get("format", "")

        pdf_version = None
        if fmt.lower().startswith("pdf"):
            parts = fmt.split()
            if len(parts) > 1:
                pdf_version = parts[1]

        return {
            "page_count": document.page_count,
            "author": meta.get("author") or None,
            "is_password_protected": bool(document.needs_pass),
            "pdf_version": pdf_version,
        }
