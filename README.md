# 🛡️ File Validator & Metadata Extractor

Este es un proyecto monolítico desarrollado con **FastAPI** (Python) diseñado para validar la integridad de archivos mediante "Magic Numbers" y extraer metadatos profundos de imágenes JPG/PNG y documentos PDF.

## 🚀 Características Técnicas
- **Validación de Seguridad:** Identificación de archivos por firmas binarias, no solo por extensión.
- **Extracción de Metadatos:** Datos EXIF para imágenes y estructura interna para PDFs.
- **Persistencia:** Sistema de estadísticas (KPIs) almacenado en SQLite.
- **Arquitectura:** Monolito funcional con separación de responsabilidades (API, Procesamiento, Datos).

---

## 🛠️ Requisitos Previos

Antes de comenzar, asegúrate de tener instalado:
- **Python 3.9+**
- **Git**
- (Opcional) **libmagic** (Si estás en Linux/macOS, es necesaria para la detección de tipos de archivos).

---

## 💻 Instalación y Configuración

Sigue estos pasos para levantar el proyecto en tu máquina local:

### 1. Clonar el repositorio
```bash
git clone [https://github.com/TU_USUARIO/TU_REPOSITORIO.git](https://github.com/TU_USUARIO/TU_REPOSITORIO.git)
cd ANALIZADOR-METADATOS
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --reload