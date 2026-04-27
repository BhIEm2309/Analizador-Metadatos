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

        gps_data = None
        if "GPSInfo" in exif_map:
            gps_raw = raw_exif.get_ifd(0x8825)
            gps_data = _parse_gps(gps_raw)

        software = exif_map.get("Software")
        datetime_original = exif_map.get("DateTimeOriginal")
        datetime_digitized = exif_map.get("DateTimeDigitized")
        datetime_modified = exif_map.get("DateTime")

        make = exif_map.get("Make")
        model = exif_map.get("Model")
        lens_model = exif_map.get("LensModel")
        exposure_time = exif_map.get("ExposureTime")
        f_number = exif_map.get("FNumber")
        iso = exif_map.get("ISOSpeedRatings")
        focal_length = exif_map.get("FocalLength")

        icc_profile = image.info.get("icc_profile")

        return {
            "format": image.format,
            "mode": image.mode,
            "dimensions": {"width": image.width, "height": image.height},
            "file_size_bytes": len(file_bytes),
            "camera_make": make,
            "camera_model": model,
            "lens_model": lens_model,
            "exposure_time": str(exposure_time) if exposure_time else None,
            "f_number": float(f_number) if f_number else None,
            "iso": iso,
            "focal_length_mm": float(focal_length) if focal_length else None,
            "datetime_original": datetime_original,
            "datetime_digitized": datetime_digitized,
            "datetime_modified": datetime_modified,
            "software": software,
            "has_gps": gps_data is not None,
            "gps_coordinates": gps_data,
            "has_icc_profile": icc_profile is not None,
            "dominant_colors": _dominant_colors(image),
            "privacy_risk": _assess_privacy_risk(exif_map, gps_data),
        }


def _parse_gps(gps_ifd: dict) -> Dict[str, Any] | None:
    """Convierte GPS IFD a coordenadas decimales legibles."""
    if not gps_ifd:
        return None
    try:
        def to_decimal(values, ref):
            d, m, s = values
            decimal = float(d) + float(m) / 60 + float(s) / 3600
            if ref in ("S", "W"):
                decimal = -decimal
            return round(decimal, 6)

        lat = to_decimal(gps_ifd.get(2, [0, 0, 0]), gps_ifd.get(1, "N"))
        lon = to_decimal(gps_ifd.get(4, [0, 0, 0]), gps_ifd.get(3, "E"))
        alt = gps_ifd.get(6)
        return {
            "latitude": lat,
            "longitude": lon,
            "altitude_m": float(alt) if alt else None,
        }
    except Exception:
        return None


def _assess_privacy_risk(exif_map: dict, gps_data) -> str:
    """Evalúa nivel de riesgo de privacidad basado en metadatos presentes."""
    risks = []
    if gps_data:
        risks.append("ubicación GPS exacta")
    if exif_map.get("Make") or exif_map.get("Model"):
        risks.append("dispositivo identificable")
    if exif_map.get("Software"):
        risks.append("software revelado")
    if exif_map.get("DateTimeOriginal"):
        risks.append("timestamp de captura")

    if not risks:
        return "BAJO"
    if "ubicación GPS exacta" in risks:
        return f"ALTO — contiene: {', '.join(risks)}"
    return f"MEDIO — contiene: {', '.join(risks)}"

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

        has_javascript = False
        has_links = False
        has_embedded_files = False
        page_sizes = []

        for page in document:
            links = page.get_links()
            if links:
                has_links = True

            rect = page.rect
            page_sizes.append({
                "width_pt": round(rect.width, 2),
                "height_pt": round(rect.height, 2),
            })

        for i in range(len(document)):
            page = document[i]
            annots = page.annots()
            if annots:
                for annot in annots:
                    if annot.info.get("content", "").lower().find("javascript") != -1:
                        has_javascript = True

        if document.embfile_count() > 0:
            has_embedded_files = True

        permissions = document.permissions
        can_print = bool(permissions & fitz.PDF_PERM_PRINT)
        can_copy = bool(permissions & fitz.PDF_PERM_COPY)
        can_modify = bool(permissions & fitz.PDF_PERM_MODIFY)

        return {
            "page_count": document.page_count,
            "pdf_version": pdf_version,
            "file_size_bytes": len(file_bytes),
            "author": meta.get("author") or None,
            "creator": meta.get("creator") or None,   
            "producer": meta.get("producer") or None,
            "title": meta.get("title") or None,
            "subject": meta.get("subject") or None,
            "keywords": meta.get("keywords") or None,
            "creation_date": meta.get("creationDate") or None,
            "modification_date": meta.get("modDate") or None,
            "is_password_protected": bool(document.needs_pass),
            "is_encrypted": document.is_encrypted,
            "permissions": {
                "can_print": can_print,
                "can_copy": can_copy,
                "can_modify": can_modify,
            },
            "has_javascript": has_javascript,
            "has_embedded_files": has_embedded_files,
            "has_external_links": has_links,
            "page_sizes": page_sizes,
            "security_risk": _assess_pdf_risk(has_javascript, has_embedded_files, document.needs_pass),
        }


def _assess_pdf_risk(has_js: bool, has_embedded: bool, needs_pass: bool) -> str:
    if has_js:
        return "ALTO — contiene JavaScript embebido"
    if has_embedded:
        return "MEDIO — contiene archivos embebidos"
    if needs_pass:
        return "MEDIO — protegido con contraseña (contenido no analizable)"
    return "BAJO"