import magic
from PIL import Image
import io

def analyze_file_logic(file_bytes: bytes, filename: str):
    # 1. Validar con Magic Numbers (Seguridad)
    mime = magic.Magic(mime=True)
    detected_type = mime.from_buffer(file_bytes)
    
    analysis = {
        "filename": filename,
        "detected_mime": detected_type,
        "is_secure": False,
        "metadata": {}
    }

    # Lógica básica para imágenes
    if "image/jpeg" in detected_type or "image/png" in detected_type:
        analysis["is_secure"] = True
        img = Image.open(io.BytesIO(file_bytes))
        analysis["metadata"] = {
            "format": img.format,
            "size": img.size, # (width, height)
            "mode": img.mode
        }
    
    return analysis